import { useCallback, useEffect, useState } from 'react'
import {
  Activity, AlertTriangle, Boxes, ClipboardList, Mic, Package,
  RefreshCw, ShoppingBasket, Wifi, WifiOff, IndianRupee, TrendingUp,
  Receipt, Printer, Share2, Volume2, Sparkles, Check
} from 'lucide-react'
import FestivalMarketingStudio from './FestivalMarketingStudio'

type Product = {
  id: number
  name: string
  aliases?: string
  unit: string
  current_stock: string | number
  minimum_stock: string | number
  purchase_cost?: string | number | null
  active?: boolean
}

type Dashboard = {
  product_count?: number
  low_stock_count?: number
  low_stock_products?: { id: number; name: string; current_stock: number; minimum_stock: number; unit: string }[]
  message?: string
}

type ApiStatus = 'loading' | 'online' | 'offline'
type JsonRecord = Record<string, unknown>

const API = '/api/v1'

async function getJson<T = unknown>(path: string): Promise<T> {
  const response = await fetch(`${API}${path}`)
  if (!response.ok) throw new Error(`${path}: ${response.status}`)
  return response.json() as Promise<T>
}

function asRecord(value: unknown): JsonRecord {
  return value && typeof value === 'object' && !Array.isArray(value) ? value as JsonRecord : {}
}

function findArray(data: unknown, preferredKeys: string[]): unknown[] {
  if (Array.isArray(data)) return data
  const record = asRecord(data)
  for (const key of preferredKeys) if (Array.isArray(record[key])) return record[key] as unknown[]
  for (const value of Object.values(record)) if (Array.isArray(value)) return value
  return []
}

function displayValue(value: unknown): string {
  if (value === null || value === undefined || value === '') return '—'
  if (typeof value === 'boolean') return value ? 'Yes' : 'No'
  if (typeof value === 'number' && Number.isFinite(value)) {
    return new Intl.NumberFormat('en-IN', { maximumFractionDigits: 3 }).format(value)
  }
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}

function buildHinglishConfirmation(items: InterpretedItem[]): string {
  const unitNames: Record<string, string> = {
    kg: 'kilo', kilogram: 'kilo', g: 'gram', gram: 'gram', grams: 'gram',
    litre: 'litre', liter: 'litre', l: 'litre', ml: 'millilitre',
    piece: 'piece', pieces: 'piece', packet: 'packet', packets: 'packet',
    dozen: 'dozen', box: 'box', bottle: 'bottle',
  }

  const summaries = items.map(item => {
    const name = item.product_name || 'product'
    const quantity = item.quantity === null ? '' : displayValue(item.quantity)
    const unit = item.unit ? (unitNames[item.unit.toLowerCase()] || item.unit) : ''
    const amount = [quantity, unit].filter(Boolean).join(' ')

    if (item.action === 'stock_in') return `${name} ${amount} stock mein add kar diya gaya hai`
    if (item.action === 'stock_out') return `${name} ${amount} stock se nikaal diya gaya hai`
    if (item.action === 'unmet_demand') return `${name} ki ${amount} customer demand note kar li gayi hai`
    return `${name} ${amount} record kar liya gaya hai`
  })

  return summaries.length
    ? `Ho gaya! ${summaries.join('. ')}.`
    : 'Transaction successfully confirm ho gaya hai.'
}

function flattenReport(value: unknown, prefix = ''): [string, unknown][] {
  if (value === null || value === undefined) return prefix ? [[prefix, value]] : []
  if (Array.isArray(value)) return prefix ? [[prefix, value]] : []
  if (typeof value !== 'object') return prefix ? [[prefix, value]] : []
  const entries: [string, unknown][] = []
  for (const [key, child] of Object.entries(value as JsonRecord)) {
    const path = prefix ? `${prefix}.${key}` : key
    if (child && typeof child === 'object' && !Array.isArray(child)) {
      entries.push(...flattenReport(child, path))
    } else {
      entries.push([path, child])
    }
  }
  return entries
}

function titleCase(key: string): string {
  return key.replace(/_/g, ' ').replace(/\b\w/g, letter => letter.toUpperCase())
}


type VoiceAction = 'auto' | 'stock_out' | 'stock_in' | 'unmet_demand'
type ProductCandidate = { id: number; name: string; unit: string }
type InterpretedItem = {
  product_id: number | null
  product_name: string | null
  quantity: number | null
  unit: string | null
  action: VoiceAction
  status: string
  source_text: string
  message: string
  candidate_products?: ProductCandidate[]
}
type Interpretation = {
  transcript: string
  items: InterpretedItem[]
  ready_to_confirm: boolean
  note: string
}


type OfflineDraft = {
  id: string
  transcript: string
  action: VoiceAction
  created_at: string
  sync_status: 'pending_sync'
}

const OFFLINE_DB = 'kuber-offline-store'
const OFFLINE_STORE = 'pending-drafts'

function openOfflineDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    if (!('indexedDB' in window)) {
      reject(new Error('This browser does not support local offline storage.'))
      return
    }
    const request = indexedDB.open(OFFLINE_DB, 1)
    request.onupgradeneeded = () => {
      const db = request.result
      if (!db.objectStoreNames.contains(OFFLINE_STORE)) {
        db.createObjectStore(OFFLINE_STORE, { keyPath: 'id' })
      }
    }
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error || new Error('Could not open offline storage.'))
  })
}

async function readOfflineDrafts(): Promise<OfflineDraft[]> {
  const db = await openOfflineDb()
  return new Promise((resolve, reject) => {
    const request = db.transaction(OFFLINE_STORE, 'readonly').objectStore(OFFLINE_STORE).getAll()
    request.onsuccess = () => { db.close(); resolve((request.result || []) as OfflineDraft[]) }
    request.onerror = () => { db.close(); reject(request.error || new Error('Could not read pending drafts.')) }
  })
}

async function saveOfflineDraft(draft: OfflineDraft): Promise<void> {
  const db = await openOfflineDb()
  return new Promise((resolve, reject) => {
    const request = db.transaction(OFFLINE_STORE, 'readwrite').objectStore(OFFLINE_STORE).put(draft)
    request.onsuccess = () => { db.close(); resolve() }
    request.onerror = () => { db.close(); reject(request.error || new Error('Could not save offline draft.')) }
  })
}

async function deleteOfflineDraft(id: string): Promise<void> {
  const db = await openOfflineDb()
  return new Promise((resolve, reject) => {
    const request = db.transaction(OFFLINE_STORE, 'readwrite').objectStore(OFFLINE_STORE).delete(id)
    request.onsuccess = () => { db.close(); resolve() }
    request.onerror = () => { db.close(); reject(request.error || new Error('Could not remove synced draft.')) }
  })
}

type SpeechRecognitionAlternativeLike = { transcript: string }
type SpeechRecognitionResultLike = { 0: SpeechRecognitionAlternativeLike }
type SpeechRecognitionEventLike = { results: ArrayLike<SpeechRecognitionResultLike> }
type SpeechRecognitionLike = {
  lang: string
  interimResults: boolean
  maxAlternatives: number
  onresult: ((event: SpeechRecognitionEventLike) => void) | null
  onerror: ((event: { error: string }) => void) | null
  onend: (() => void) | null
  start(): void
  stop(): void
}
type SpeechWindow = Window & {
  SpeechRecognition?: new () => SpeechRecognitionLike
  webkitSpeechRecognition?: new () => SpeechRecognitionLike
}

type InvoiceItemRow = {
  product_id: number | null
  product_name: string
  quantity: number
  unit: string
  unit_price: number
}

type InvoiceOutput = {
  invoice_number: string
  transaction_id?: number | null
  created_at_formatted: string
  shop_name: string
  shop_address: string
  customer_name: string
  customer_phone: string
  items: { product_id?: number | null; product_name: string; quantity: number; unit: string; unit_price: number; line_total: number }[]
  subtotal: number
  discount_amount: number
  grand_total: number
  payment_mode: string
  notes: string
  voice_announcement: string
  whatsapp_share_url: string
}

function getDefaultRate(name: string, product?: Product): number {
  const rates: Record<string, number> = {
    sugar: 44, chini: 44, cheeni: 44,
    rin: 15, 'rin soap': 15,
    'bikaneri bhujia': 30, bikaneri: 30,
    'haldiram bhujia': 35, haldiram: 35,
    rice: 52, chawal: 52,
    dal: 110,
  }
  const lower = name.toLowerCase().trim()
  if (rates[lower]) return rates[lower]
  for (const [k, v] of Object.entries(rates)) {
    if (lower.includes(k)) return v
  }
  if (product && product.purchase_cost) {
    return Math.round(Number(product.purchase_cost) * 1.2)
  }
  return 25
}

function InvoiceBuilder({
  initialItems,
  products,
  transactionId,
  onClose,
}: {
  initialItems: { product_id: number | null; product_name: string | null; quantity: number | null; unit: string | null }[]
  products: Product[]
  transactionId?: number | null
  onClose: () => void
}) {
  const [customerName, setCustomerName] = useState('Walk-in Customer')
  const [customerPhone, setCustomerPhone] = useState('')
  const [shopName, setShopName] = useState('Apna Kirana Store')
  const [shopAddress, setShopAddress] = useState('Near Main Market, Delhi NCR')
  const [discountAmount, setDiscountAmount] = useState<number>(0)
  const [paymentMode, setPaymentMode] = useState('Cash')
  const [notes, setNotes] = useState('Thank you for shopping with us! Visit again.')
  
  const [rows, setRows] = useState<InvoiceItemRow[]>(() => {
    return (initialItems.length ? initialItems : [{ product_id: null, product_name: 'Sugar', quantity: 1, unit: 'kg' }]).map(item => {
      const prod = products.find(p => p.id === item.product_id)
      const name = item.product_name || prod?.name || 'Item'
      const rate = getDefaultRate(name, prod)
      return {
        product_id: item.product_id,
        product_name: name,
        quantity: item.quantity || 1,
        unit: item.unit || prod?.unit || 'unit',
        unit_price: rate,
      }
    })
  })

  const [generatedInvoice, setGeneratedInvoice] = useState<InvoiceOutput | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const subtotal = rows.reduce((acc, r) => acc + (r.quantity * r.unit_price), 0)
  const grandTotal = Math.max(0, subtotal - discountAmount)

  function updateRow(index: number, patch: Partial<InvoiceItemRow>) {
    setRows(current => current.map((r, i) => i === index ? { ...r, ...patch } : r))
  }

  function removeRow(index: number) {
    setRows(current => current.filter((_, i) => i !== index))
  }

  function addRow() {
    setRows(current => [
      ...current,
      { product_id: null, product_name: '', quantity: 1, unit: 'kg', unit_price: 20 }
    ])
  }

  async function generateBill() {
    if (!rows.length) {
      setError('Invoice must have at least one product.')
      return
    }
    setLoading(true)
    setError('')
    try {
      const payload = {
        transaction_id: transactionId,
        customer_name: customerName.trim() || 'Walk-in Customer',
        customer_phone: customerPhone.trim(),
        shop_name: shopName.trim(),
        shop_address: shopAddress.trim(),
        items: rows.map(r => ({
          product_id: r.product_id,
          product_name: r.product_name,
          quantity: Number(r.quantity),
          unit: r.unit,
          unit_price: Number(r.unit_price),
        })),
        discount_amount: Number(discountAmount) || 0,
        payment_mode: paymentMode,
        notes: notes.trim(),
      }

      const res = await fetch(`${API}/invoices/generate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Could not generate invoice.')
      setGeneratedInvoice(data)

      if ('speechSynthesis' in window && data.voice_announcement) {
        const u = new SpeechSynthesisUtterance(data.voice_announcement)
        u.lang = 'hi-IN'
        window.speechSynthesis.cancel()
        window.speechSynthesis.speak(u)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Bill generation failed.')
    } finally {
      setLoading(false)
    }
  }

  function speakAnnouncement() {
    if ('speechSynthesis' in window && generatedInvoice?.voice_announcement) {
      const u = new SpeechSynthesisUtterance(generatedInvoice.voice_announcement)
      u.lang = 'hi-IN'
      window.speechSynthesis.cancel()
      window.speechSynthesis.speak(u)
    }
  }

  return (
    <div className="bill-builder-card">
      <div className="panel-heading">
        <div>
          <h3>🧾 Kirana Bill & Invoice Generator</h3>
          <p>Review customer items, edit rates, apply negotiated discounts, and generate final invoice.</p>
        </div>
        <button type="button" className="text-button" onClick={onClose}>✕ Close</button>
      </div>

      {!generatedInvoice ? (
        <>
          <div className="bill-settings-grid">
            <div className="bill-field">
              <label>Customer Name</label>
              <input className="bill-input" value={customerName} onChange={e => setCustomerName(e.target.value)} placeholder="e.g. Ramesh ji / Walk-in"/>
            </div>
            <div className="bill-field">
              <label>WhatsApp Phone (Optional)</label>
              <input className="bill-input" value={customerPhone} onChange={e => setCustomerPhone(e.target.value)} placeholder="e.g. 9876543210"/>
            </div>
            <div className="bill-field">
              <label>Special Discount (₹)</label>
              <input className="bill-input" type="number" min="0" step="1" value={discountAmount} onChange={e => setDiscountAmount(Number(e.target.value))}/>
            </div>
            <div className="bill-field">
              <label>Payment Mode</label>
              <select className="bill-input" value={paymentMode} onChange={e => setPaymentMode(e.target.value)}>
                <option value="Cash">💵 Cash</option>
                <option value="UPI">📱 UPI / QR</option>
                <option value="Khata / Due">📒 Khata / Due</option>
              </select>
            </div>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Product Name</th>
                  <th>Quantity</th>
                  <th>Unit</th>
                  <th>Rate (₹)</th>
                  <th>Line Total</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row, idx) => (
                  <tr key={idx}>
                    <td>
                      <input className="bill-input" value={row.product_name} onChange={e => updateRow(idx, { product_name: e.target.value })}/>
                    </td>
                    <td>
                      <input className="bill-input" type="number" min="0.01" step="0.01" style={{ width: '80px' }} value={row.quantity} onChange={e => updateRow(idx, { quantity: Number(e.target.value) })}/>
                    </td>
                    <td>
                      <input className="bill-input" style={{ width: '75px' }} value={row.unit} onChange={e => updateRow(idx, { unit: e.target.value })}/>
                    </td>
                    <td>
                      <input className="bill-input" type="number" min="0" step="0.5" style={{ width: '90px' }} value={row.unit_price} onChange={e => updateRow(idx, { unit_price: Number(e.target.value) })}/>
                    </td>
                    <td>
                      <b>₹{(row.quantity * row.unit_price).toFixed(2)}</b>
                    </td>
                    <td>
                      <button type="button" className="text-button remove-draft" onClick={() => removeRow(idx)}>✕</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <button type="button" className="text-button" onClick={addRow} style={{ marginTop: '10px' }}>＋ Add Item</button>

          {error && <div className="error-banner" style={{ marginTop: '12px' }}>{error}</div>}

          <div className="bill-summary-bar">
            <div>
              <span>Subtotal: ₹{subtotal.toFixed(2)} | Discount: -₹{discountAmount.toFixed(2)} | </span>
              <b>Grand Total: ₹{grandTotal.toFixed(2)}</b>
            </div>
            <button className="primary-button" onClick={generateBill} disabled={loading || !rows.length} style={{ background: '#d7f36b', color: '#102c32' }}>
              {loading ? 'Generating…' : '✓ Approve & Create Final Bill'}
            </button>
          </div>
        </>
      ) : (
        <div>
          <div className="success-banner" style={{ marginBottom: '16px' }}>
            🎉 Invoice <b>{generatedInvoice.invoice_number}</b> has been generated & saved to database!
          </div>

          <div className="receipt-wrapper">
            <div className="receipt-card" id="printable-receipt">
              <div className="receipt-header">
                <h3>{generatedInvoice.shop_name}</h3>
                <p>{generatedInvoice.shop_address}</p>
                <p>CASH MEMO / RETAIL INVOICE</p>
              </div>

              <div className="receipt-meta">
                <span><b>Bill:</b> {generatedInvoice.invoice_number}</span>
                <span>{generatedInvoice.created_at_formatted}</span>
              </div>
              <div className="receipt-meta">
                <span><b>Cust:</b> {generatedInvoice.customer_name}</span>
                <span>{generatedInvoice.customer_phone || ''}</span>
              </div>

              <table className="receipt-table">
                <thead>
                  <tr>
                    <th>Item</th>
                    <th className="num">Qty</th>
                    <th className="num">Rate</th>
                    <th className="num">Amt</th>
                  </tr>
                </thead>
                <tbody>
                  {generatedInvoice.items.map((it, i) => (
                    <tr key={i}>
                      <td>{it.product_name}</td>
                      <td className="num">{it.quantity} {it.unit}</td>
                      <td className="num">₹{it.unit_price}</td>
                      <td className="num">₹{it.line_total.toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <div className="receipt-totals">
                <div className="receipt-row">
                  <span>Subtotal:</span>
                  <span>₹{generatedInvoice.subtotal.toFixed(2)}</span>
                </div>
                {generatedInvoice.discount_amount > 0 && (
                  <div className="receipt-row" style={{ color: '#287d57' }}>
                    <span>Special Discount:</span>
                    <span>-₹{generatedInvoice.discount_amount.toFixed(2)}</span>
                  </div>
                )}
                <div className="receipt-row receipt-grand-total">
                  <span>TOTAL AMOUNT:</span>
                  <span>₹{generatedInvoice.grand_total.toFixed(2)}</span>
                </div>
                <div className="receipt-row">
                  <span>Payment Mode:</span>
                  <span><b>{generatedInvoice.payment_mode}</b></span>
                </div>
              </div>

              <div className="receipt-footer">
                <p>_{generatedInvoice.notes}_</p>
                <p>Kuber Kirana Intelligence · Visit Again!</p>
              </div>

              <div className="receipt-actions">
                <button type="button" className="primary-button" onClick={() => window.print()}>
                  <Printer size={15} style={{ marginRight: '5px', verticalAlign: 'middle' }}/> Print Receipt
                </button>
                <button type="button" className="voice-button" style={{ background: '#25d366', color: 'white', marginTop: 0 }} onClick={() => window.open(generatedInvoice.whatsapp_share_url, '_blank')}>
                  <Share2 size={15} style={{ marginRight: '5px', verticalAlign: 'middle' }}/> WhatsApp Bill
                </button>
                <button type="button" className="icon-button" onClick={speakAnnouncement} title="Read Out Voice">
                  <Volume2 size={16}/>
                </button>
                <button type="button" className="text-button" onClick={() => setGeneratedInvoice(null)}>
                  New Bill
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function VoiceAssistant({ products, onConfirmed }: { products: Product[]; onConfirmed: () => void }) {
  const [transcript, setTranscript] = useState('')
  const [action, setAction] = useState<VoiceAction>('auto')
  const [interpretation, setInterpretation] = useState<Interpretation | null>(null)
  const [listening, setListening] = useState(false)
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [lastConfirmedTransactionId, setLastConfirmedTransactionId] =
  useState<number | null>(null)
  const [pendingDrafts, setPendingDrafts] = useState<OfflineDraft[]>([])
  const [activeDraftId, setActiveDraftId] = useState<string | null>(null)
  const [showInvoiceBuilder, setShowInvoiceBuilder] = useState(false)
  const [invoiceSourceItems, setInvoiceSourceItems] = useState<{ product_id: number | null; product_name: string | null; quantity: number | null; unit: string | null }[]>([])

  const refreshPendingDrafts = useCallback(async () => {
    try {
      const drafts = await readOfflineDrafts()
      drafts.sort((a, b) => a.created_at.localeCompare(b.created_at))
      setPendingDrafts(drafts)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Offline storage is unavailable.')
    }
  }, [])

  useEffect(() => {
    void refreshPendingDrafts()
    const handleOnline = () => {
      setNotice('Internet connection restored. Load a Pending Sync draft below to interpret and review it before saving.')
      void refreshPendingDrafts()
    }
    const handleOffline = () => setNotice('You are offline. New captures can be saved locally as Pending Sync drafts.')
    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)
    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [refreshPendingDrafts])

  async function queueOfflineCapture() {
    const draft: OfflineDraft = {
      id: activeDraftId || (typeof crypto !== 'undefined' && 'randomUUID' in crypto
        ? crypto.randomUUID()
        : `kuber-${Date.now()}-${Math.random().toString(36).slice(2)}`),
      transcript: transcript.trim(),
      action,
      created_at: new Date().toISOString(),
      sync_status: 'pending_sync',
    }
    await saveOfflineDraft(draft)
    setActiveDraftId(draft.id)
    await refreshPendingDrafts()
    setInterpretation(null)
    setNotice('Saved on this device as Pending Sync. Inventory has not changed. Reconnect, load this draft and review it before confirmation.')
  }

  async function loadPendingDraft(draft: OfflineDraft) {
    setTranscript(draft.transcript)
    setAction(draft.action)
    setActiveDraftId(draft.id)
    setInterpretation(null)
    setError('')
    setNotice('Draft loaded. Interpret it when the backend is available, then review every item before confirmation.')
  }

  async function removePendingDraft(id: string) {
    try {
      await deleteOfflineDraft(id)
      if (activeDraftId === id) setActiveDraftId(null)
      await refreshPendingDrafts()
      setNotice('Pending draft removed from this device. No inventory was changed.')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not remove pending draft.')
    }
  }

  function startListening() {
    setError('')
    setNotice('')
    const speechWindow = window as SpeechWindow
    const Recognition = speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition
    if (!Recognition) {
      setNotice('Speech recognition is not supported in this browser. Type your command below instead.')
      return
    }
    const recognition = new Recognition()
    recognition.lang = 'hi-IN'
    recognition.interimResults = false
    recognition.maxAlternatives = 1
    recognition.onresult = event => {
      const spoken = event.results[0]?.[0]?.transcript || ''
      setTranscript(current => current ? `${current} ${spoken}` : spoken)
    }
    recognition.onerror = event => {
      setError(`Microphone error: ${event.error}. You can type the command instead.`)
      setListening(false)
    }
    recognition.onend = () => setListening(false)
    try {
      setListening(true)
      recognition.start()
    } catch {
      setListening(false)
      setError('Could not start the microphone. Check browser microphone permission.')
    }
  }

  async function interpret() {
    if (!transcript.trim()) {
      setError('Please speak or type a stock command first.')
      return
    }
    if (!navigator.onLine) {
      try { await queueOfflineCapture() } catch (err) {
        setError(err instanceof Error ? err.message : 'Could not save this capture offline.')
      }
      return
    }
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const response = await fetch(`${API}/voice/interpret`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ transcript: transcript.trim(), action }),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Could not interpret this command.')
      const result = data as Interpretation
      // If the shopkeeper omits a unit, use the matched product's catalogue unit.
      // Explicit kg/g/l units returned by the parser are preserved.
      result.items = result.items.map(item => {
        const product = products.find(p => p.id === item.product_id)
        return item.unit === 'unit' && product ? { ...item, unit: product.unit } : item
      })
      setInterpretation(result)
      if (!result.items.length) setNotice('No product and quantity combination was recognized. Try a simpler phrase.')
    } catch (err) {
      if (err instanceof TypeError || !navigator.onLine) {
        try { await queueOfflineCapture() } catch (storageErr) {
          setError(storageErr instanceof Error ? storageErr.message : 'Connection failed and offline save was unsuccessful.')
        }
      } else {
        setError(err instanceof Error ? err.message : 'Interpretation failed.')
      }
    } finally {
      setBusy(false)
    }
  }

  function updateItem(index: number, patch: Partial<InterpretedItem>) {
    setInterpretation(current => current ? {
      ...current,
      items: current.items.map((item, itemIndex) => itemIndex === index ? { ...item, ...patch, status: 'ready', message: 'Edited by shopkeeper. Review before confirmation.' } : item),
    } : current)
  }

  function removeItem(index: number) {
    setInterpretation(current => current ? {
      ...current,
      items: current.items.filter((_, itemIndex) => itemIndex !== index),
    } : current)
    setNotice('Item removed from this review. Inventory has not changed.')
    setError('')
  }

  const canConfirm = Boolean(interpretation?.items.length) && interpretation!.items.every(item =>
    item.quantity !== null && Number(item.quantity) > 0 && Boolean(item.unit) &&
    (item.product_id !== null || (action === 'unmet_demand' && Boolean(item.product_name)))
  )

  async function confirm() {
    if (!interpretation || !canConfirm) return
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const key = activeDraftId
        ? `kuber-offline-${activeDraftId}`
        : (typeof crypto !== 'undefined' && 'randomUUID' in crypto
          ? crypto.randomUUID()
          : `kuber-${Date.now()}-${Math.random().toString(36).slice(2)}`)
      const payload = {
        idempotency_key: key,
        items: interpretation.items.map(item => ({
          product_id: item.product_id,
          product_name: item.product_name,
          quantity: Number(item.quantity),
          unit: item.unit,
          action: item.action,
        })),
      }
      const response = await fetch(`${API}/transactions/confirm`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Could not confirm this transaction.')
      setLastConfirmedTransactionId(Number(data.transaction_id))
      setNotice(`Transaction #${data.transaction_id} saved successfully.`)
      if (activeDraftId) {
        await deleteOfflineDraft(activeDraftId)
        setActiveDraftId(null)
        await refreshPendingDrafts()
      }
      setInterpretation(null)
      setTranscript('')
      onConfirmed()
      if ('speechSynthesis' in window) {
        const utterance = new SpeechSynthesisUtterance(
          buildHinglishConfirmation(interpretation.items)
        )
        utterance.lang = 'hi-IN'
        window.speechSynthesis.cancel()
        window.speechSynthesis.speak(utterance)
      }
    } catch (err) {
      if (err instanceof TypeError || !navigator.onLine) {
        try {
          if (!activeDraftId) await queueOfflineCapture()
          else setNotice('Connection lost. This transaction remains Pending Sync on this device; retry when the backend is available.')
        } catch (storageErr) {
          setError(storageErr instanceof Error ? storageErr.message : 'Confirmation failed and the offline draft could not be saved.')
        }
      } else {
        setError(err instanceof Error ? err.message : 'Confirmation failed. No success was reported.')
      }
    } finally {
      setBusy(false)
    }
  }
  async function undoLastTransaction() {
  if (lastConfirmedTransactionId === null) {
    setError('There is no recently confirmed transaction to undo.')
    return
  }

  const approved = window.confirm(
    `Undo transaction #${lastConfirmedTransactionId}? This will reverse its recorded changes.`
  )

  if (!approved) return

  setBusy(true)
  setError('')
  setNotice('')

  try {
    const key = typeof crypto !== 'undefined' && 'randomUUID' in crypto
      ? crypto.randomUUID()
      : `kuber-undo-${Date.now()}`

    const response = await fetch(
      `${API}/transactions/${lastConfirmedTransactionId}/undo`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ idempotency_key: key }),
      }
    )

    const data = await response.json()

    if (!response.ok) {
      throw new Error(
        typeof data.detail === 'string'
          ? data.detail
          : 'Could not undo this transaction.'
      )
    }

    setNotice(data.message || 'Transaction successfully reversed.')
    setLastConfirmedTransactionId(null)

    onConfirmed()

    if ('speechSynthesis' in window) {
      const utterance = new SpeechSynthesisUtterance(
        'Transaction successfully reversed.'
      )
      utterance.lang = 'hi-IN'
      window.speechSynthesis.speak(utterance)
    }
  } catch (err) {
    setError(err instanceof Error ? err.message : 'Undo failed.')
  } finally {
    setBusy(false)
  }
}

  return (
    <section className="panel voice-panel">
      <div className="panel-heading"><div><h3>Kuber Voice Assistant</h3><p>Speak naturally in Hindi, Hinglish or English. Review every item before saving.</p></div><span className="pill">Microphone + text</span></div>
      <div className="voice-action-row">
        <label className="field-label" htmlFor="voice-action">What are you recording?</label>
        <select id="voice-action" className="date-input action-select" value={action} onChange={event => { setAction(event.target.value as VoiceAction); setInterpretation(null) }}>
          <option value="auto">✨ Auto-detect action</option>
          <option value="stock_out">Stock out · Sale / used stock</option>
          <option value="stock_in">Stock in · New purchase received</option>
          <option value="unmet_demand">Customer demand · Product unavailable</option>
        </select>
      </div>
      <div className="voice-input-area">
        <textarea className="voice-transcript" value={transcript} onChange={event => setTranscript(event.target.value)} placeholder={'Try: "2 kilo chini, nahi dedh kilo chini, aur 2 Rin sabun"'} rows={3}/>
        <div className="voice-controls">
          <button className={`voice-button mic-control ${listening ? 'listening' : ''}`} onClick={startListening} disabled={listening || busy}><Mic size={17}/>{listening ? 'Listening…' : 'Speak command'}</button>
          <button className="primary-button" onClick={interpret} disabled={busy || !transcript.trim()}>{busy ? 'Processing…' : 'Interpret command'}</button>
        </div>
        <p className="helper-text">Speech recognition availability depends on your browser. If the microphone is unavailable, type the same command above.</p>
      </div>

      {notice && <div className="success-banner">{notice}</div>}
      {error && <div className="error-banner">{error}</div>}

      <div className="offline-queue">
        <div className="offline-queue-heading">
          <div><strong>Offline capture queue</strong><small>{pendingDrafts.length} draft(s) waiting for review and sync</small></div>
          <span className={`pill ${pendingDrafts.length ? 'danger' : 'good'}`}>{pendingDrafts.length ? 'Pending Sync' : 'All caught up'}</span>
        </div>
        {!pendingDrafts.length ? <p className="helper-text">No pending offline captures on this device.</p> :
          pendingDrafts.map(draft => <div className="offline-draft" key={draft.id}>
            <div><b>{draft.transcript}</b><small>{draft.action.replace('_', ' ')} · {new Date(draft.created_at).toLocaleString()}</small></div>
            <div className="offline-draft-actions">
              <button className="text-button" onClick={() => void loadPendingDraft(draft)}>Load for review</button>
              <button className="text-button remove-draft" onClick={() => void removePendingDraft(draft.id)}>Remove</button>
            </div>
          </div>)}
      </div>

      {interpretation && <div className="voice-review">
        <div className="review-heading"><div><h4>Review before confirmation</h4><p>{interpretation.note}</p></div><span className="pill">{interpretation.items.length} item(s)</span></div>
        {interpretation.items.length === 0 ? <p className="empty">All items have been removed. Interpret another command to start a new review.</p> :
        <>
        <div className="table-wrap"><table><thead><tr><th>Recognized text</th><th>Product</th><th>Quantity</th><th>Unit</th><th>Check</th><th>Action</th></tr></thead><tbody>
          {interpretation.items.map((item, index) => <tr key={`${index}-${item.source_text}`}>
            <td>{item.source_text}</td>
            <td><select className="review-select" value={item.product_id ?? ''} onChange={event => {
              const selected = products.find(product => product.id === Number(event.target.value))
              updateItem(index, { product_id: selected?.id ?? null, product_name: selected?.name ?? null, unit: selected?.unit ?? item.unit })
            }}><option value="">Select product</option>{products.map(product => <option key={product.id} value={product.id}>{product.name}</option>)}</select>
              {item.candidate_products?.length ? <div className="candidate-suggestions">
                <small>Possible matches — choose one:</small>
                {item.candidate_products.map(candidate => <button type="button" className="text-button" key={candidate.id} onClick={() => updateItem(index, { product_id: candidate.id, product_name: candidate.name, unit: candidate.unit })}>{candidate.name}</button>)}
              </div> : null}
            </td>
            <td><input className="review-number" type="number" min="0.001" step="0.001" value={item.quantity ?? ''} onChange={event => updateItem(index, { quantity: event.target.value === '' ? null : Number(event.target.value) })}/></td>
            <td><select className="review-select unit-select" value={item.unit ?? ''} onChange={event => updateItem(index, { unit: event.target.value })}><option value="">Unit</option>{[...new Set([item.unit, ...products.map(product => product.unit)].filter(Boolean) as string[])].map(unit => <option key={unit} value={unit}>{unit}</option>)}</select></td>
            <td><span className={item.product_id && item.quantity && item.unit ? 'pill good' : 'pill danger'}>{item.product_id && item.quantity && item.unit ? 'Ready' : 'Needs review'}</span></td>
            <td><button type="button" className="text-button remove-draft" onClick={() => removeItem(index)} disabled={busy} aria-label={`Remove ${item.product_name || item.source_text || 'item'}`}>Remove</button></td>
          </tr>)}
        </tbody></table></div>
        <div className="review-footer">
          <p>Inventory is unchanged until you confirm. Check every product, quantity and unit.</p>
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            <button
              type="button"
              className="voice-button"
              style={{ background: '#102c32', color: '#d7f36b', marginTop: 0 }}
              onClick={() => {
                setInvoiceSourceItems(interpretation.items)
                setShowInvoiceBuilder(true)
              }}
            >
              <Receipt size={16} style={{ marginRight: '6px', verticalAlign: 'middle' }}/>
              🧾 Review & Create Bill
            </button>
            <button className="primary-button" onClick={confirm} disabled={busy || !canConfirm}>
              {busy ? 'Saving…' : 'Confirm and update'}
            </button>
          </div>
        </div>
        </>}
      </div>}

      {showInvoiceBuilder && (
        <InvoiceBuilder
          initialItems={invoiceSourceItems.length ? invoiceSourceItems : (interpretation?.items || [])}
          products={products}
          transactionId={lastConfirmedTransactionId}
          onClose={() => setShowInvoiceBuilder(false)}
        />
      )}

      {lastConfirmedTransactionId !== null && (
        <div className="success-banner" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
          <div>
            <p style={{ margin: 0 }}>Transaction #{lastConfirmedTransactionId} was confirmed.</p>
          </div>
          <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
            <button
              type="button"
              className="primary-button"
              style={{ background: '#287d57', color: 'white', padding: '8px 12px' }}
              onClick={() => {
                setShowInvoiceBuilder(true)
              }}
            >
              <Receipt size={14} style={{ marginRight: '5px', verticalAlign: 'middle' }}/> Generate Final Invoice
            </button>
            <button
              className="text-button"
              onClick={() => void undoLastTransaction()}
              disabled={busy}
            >
              {busy ? 'Processing…' : '↶ Undo last transaction'}
            </button>
          </div>
        </div>
      )}
    </section>
  )
}



function ProductManagement({ products, onSaved }: { products: Product[]; onSaved: () => void }) {
  const [mode, setMode] = useState<'add' | 'edit'>('add')
  const [selectedId, setSelectedId] = useState<number | ''>('')
  const [name, setName] = useState('')
  const [aliases, setAliases] = useState('')
  const [unit, setUnit] = useState('kg')
  const [initialStock, setInitialStock] = useState('0')
  const [minimumStock, setMinimumStock] = useState('0')
  const [purchaseCost, setPurchaseCost] = useState('')
  const [active, setActive] = useState(true)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  function loadSelected(id: number | '') {
    setSelectedId(id)
    const product = products.find(item => item.id === id)
    if (!product) return
    setName(product.name)
    setAliases(product.aliases || '')
    setUnit(product.unit)
    setMinimumStock(String(product.minimum_stock ?? 0))
    setPurchaseCost(product.purchase_cost == null ? '' : String(product.purchase_cost))
    setActive(product.active !== false)
  }

  function changeMode(next: 'add' | 'edit') {
    setMode(next)
    setMessage('')
    setError('')
    if (next === 'add') {
      setSelectedId('')
      setName('')
      setAliases('')
      setUnit('kg')
      setInitialStock('0')
      setMinimumStock('0')
      setPurchaseCost('')
      setActive(true)
    } else if (products.length && selectedId === '') {
      loadSelected(products[0].id)
    }
  }

  async function saveProduct() {
    setBusy(true)
    setError('')
    setMessage('')
    try {
      if (!name.trim()) throw new Error('Enter a product name.')
      const cost = purchaseCost.trim() === '' ? null : Number(purchaseCost)
      if (cost !== null && (!Number.isFinite(cost) || cost < 0)) throw new Error('Purchase cost must be zero or greater.')
      const minimum = Number(minimumStock)
      if (!Number.isFinite(minimum) || minimum < 0) throw new Error('Minimum stock must be zero or greater.')

      const isAdd = mode === 'add'
      const payload = isAdd ? {
        name: name.trim(),
        aliases: aliases.trim(),
        unit,
        initial_stock: Number(initialStock || 0),
        minimum_stock: minimum,
        purchase_cost: cost,
      } : {
        name: name.trim(),
        aliases: aliases.trim(),
        unit,
        minimum_stock: minimum,
        purchase_cost: cost,
        active,
      }

      if (isAdd && (!Number.isFinite(Number(initialStock)) || Number(initialStock) < 0)) {
        throw new Error('Opening stock must be zero or greater.')
      }
      if (!isAdd && selectedId === '') throw new Error('Select a product to edit.')

      const response = await fetch(isAdd ? `${API}/products` : `${API}/products/${selectedId}`, {
        method: isAdd ? 'POST' : 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Could not save product.')
      setMessage(isAdd ? `${data.name} was added successfully.` : `${data.name} was updated successfully.`)
      if (isAdd) {
        setName('')
        setAliases('')
        setInitialStock('0')
        setMinimumStock('0')
        setPurchaseCost('')
      }
      onSaved()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Product could not be saved.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="panel product-management">
      <div className="panel-heading">
        <div><h3>Product catalogue</h3><p>Add products or maintain names, Hindi aliases and stock thresholds.</p></div>
        <span className="pill">{products.length} products</span>
      </div>
      <div className="product-mode-tabs">
        <button className={mode === 'add' ? 'mode-tab active' : 'mode-tab'} onClick={() => changeMode('add')}>＋ Add product</button>
        <button className={mode === 'edit' ? 'mode-tab active' : 'mode-tab'} onClick={() => changeMode('edit')}>Edit product</button>
      </div>

      {mode === 'edit' && <div className="product-field full-field">
        <label htmlFor="edit-product-select">Choose product</label>
        <select id="edit-product-select" className="product-input" value={selectedId} onChange={event => loadSelected(event.target.value ? Number(event.target.value) : '')}>
          <option value="">Select a product</option>
          {products.map(product => <option key={product.id} value={product.id}>{product.name}</option>)}
        </select>
      </div>}

      <div className="product-form-grid">
        <div className="product-field">
          <label htmlFor="product-name">Product name</label>
          <input id="product-name" className="product-input" value={name} onChange={event => setName(event.target.value)} placeholder="e.g. Milk"/>
        </div>
        <div className="product-field">
          <label htmlFor="product-unit">Unit</label>
          <select id="product-unit" className="product-input" value={unit} onChange={event => setUnit(event.target.value)}>
            <option value="kg">Kilogram (kg)</option><option value="litre">Litre</option><option value="gram">Gram</option><option value="packet">Packet</option><option value="unit">Piece / unit</option><option value="dozen">Dozen</option><option value="box">Box</option>
          </select>
        </div>
        <div className="product-field full-field">
          <label htmlFor="product-aliases">English, Hinglish and Hindi aliases</label>
          <input id="product-aliases" className="product-input" value={aliases} onChange={event => setAliases(event.target.value)} placeholder="milk,doodh,दूध"/>
          <small>Separate aliases with commas. Add the words customers and staff commonly use.</small>
        </div>
        {mode === 'add' && <div className="product-field">
          <label htmlFor="product-opening-stock">Opening stock</label>
          <input id="product-opening-stock" className="product-input" type="number" min="0" step="0.001" value={initialStock} onChange={event => setInitialStock(event.target.value)}/>
        </div>}
        <div className="product-field">
          <label htmlFor="product-minimum-stock">Minimum stock threshold</label>
          <input id="product-minimum-stock" className="product-input" type="number" min="0" step="0.001" value={minimumStock} onChange={event => setMinimumStock(event.target.value)}/>
        </div>
        <div className="product-field">
          <label htmlFor="product-purchase-cost">Purchase cost per {unit} (₹)</label>
          <input id="product-purchase-cost" className="product-input" type="number" min="0" step="0.01" value={purchaseCost} onChange={event => setPurchaseCost(event.target.value)} placeholder="Optional"/>
        </div>
        {mode === 'edit' && <label className="product-active-toggle"><input type="checkbox" checked={active} onChange={event => setActive(event.target.checked)}/> Product is active and available for voice matching</label>}
      </div>

      {message && <div className="success-banner">{message}</div>}
      {error && <div className="error-banner">{error}</div>}
      <div className="product-form-footer">
        <p>{mode === 'add' ? 'Opening stock is recorded as a stock-in movement. Existing stock is never overwritten.' : 'Current stock cannot be edited here. Record stock changes through Voice Assistant to preserve the ledger.'}</p>
        <button className="primary-button" onClick={saveProduct} disabled={busy || (mode === 'edit' && selectedId === '')}>{busy ? 'Saving…' : mode === 'add' ? 'Add product' : 'Save changes'}</button>
      </div>
    </section>
  )
}

type SavedInvoice = {
  id: number
  invoice_number: string
  transaction_id: number | null
  customer_name: string
  customer_phone: string
  subtotal: number
  discount_amount: number
  grand_total: number
  payment_mode: string
  created_at: string
  items: { product_name: string; quantity: number; unit: string; unit_price: number; line_total: number }[]
}

function InvoicesHistory({ products }: { products: Product[] }) {
  const [invoices, setInvoices] = useState<SavedInvoice[]>([])
  const [loading, setLoading] = useState(true)
  const [showBuilder, setShowBuilder] = useState(false)

  const fetchInvoices = useCallback(async () => {
    setLoading(true)
    try {
      const res = await fetch(`${API}/invoices/recent`)
      const data = await res.json()
      setInvoices(data.invoices || [])
    } catch {
      // offline fallback
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void fetchInvoices()
  }, [fetchInvoices])

  function shareWhatsApp(inv: SavedInvoice) {
    const text = encodeURIComponent(
      `🧾 *CASH MEMO / INVOICE*\n` +
      `Bill No: *${inv.invoice_number}*\n` +
      `Customer: ${inv.customer_name}\n` +
      `--------------------------------\n` +
      (inv.items || []).map((it, i) => `${i + 1}. ${it.product_name} (${it.quantity} ${it.unit}) = ₹${it.line_total}`).join('\n') +
      `\n--------------------------------\n` +
      `Subtotal: ₹${inv.subtotal.toFixed(2)}\n` +
      (inv.discount_amount > 0 ? `Special Discount: -₹${inv.discount_amount.toFixed(2)}\n` : '') +
      `*GRAND TOTAL: ₹${inv.grand_total.toFixed(2)}*\n` +
      `Payment: ${inv.payment_mode}\n` +
      `Visit again! 🙏`
    )
    window.open(`https://api.whatsapp.com/send?text=${text}`, '_blank')
  }

  return (
    <section className="panel">
      <div className="panel-heading">
        <div>
          <h3>🧾 Customer Invoices & Cash Memos</h3>
          <p>Approved customer bills, discount records, payment modes, and WhatsApp receipts.</p>
        </div>
        <button className="primary-button" onClick={() => setShowBuilder(!showBuilder)}>
          {showBuilder ? '✕ Close Generator' : '＋ Create New Bill'}
        </button>
      </div>

      {showBuilder && (
        <InvoiceBuilder
          initialItems={[]}
          products={products}
          onClose={() => {
            setShowBuilder(false)
            void fetchInvoices()
          }}
        />
      )}

      {loading ? (
        <div className="empty">Loading recent invoices…</div>
      ) : !invoices.length ? (
        <div className="empty">No customer invoices created yet. Speak a transaction or tap "Create New Bill" above.</div>
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Invoice #</th>
                <th>Date & Time</th>
                <th>Customer</th>
                <th>Subtotal</th>
                <th>Discount</th>
                <th>Final Amount</th>
                <th>Payment Mode</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {invoices.map(inv => (
                <tr key={inv.id}>
                  <td><b>{inv.invoice_number}</b></td>
                  <td>{inv.created_at ? new Date(inv.created_at).toLocaleString('en-IN') : '—'}</td>
                  <td>{inv.customer_name}</td>
                  <td>₹{inv.subtotal.toFixed(2)}</td>
                  <td style={{ color: inv.discount_amount > 0 ? '#287d57' : 'inherit' }}>
                    {inv.discount_amount > 0 ? `-₹${inv.discount_amount.toFixed(2)}` : '₹0'}
                  </td>
                  <td><b style={{ color: '#173c40' }}>₹{inv.grand_total.toFixed(2)}</b></td>
                  <td><span className="pill good">{inv.payment_mode}</span></td>
                  <td>
                    <div style={{ display: 'flex', gap: '8px' }}>
                      <button type="button" className="text-button" onClick={() => shareWhatsApp(inv)}>
                        <Share2 size={13} style={{ marginRight: '3px', verticalAlign: 'middle' }}/> WhatsApp
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}


export default function App() {
  const [products, setProducts] = useState<Product[]>([])
  const [dashboard, setDashboard] = useState<Dashboard | null>(null)
  const [demand, setDemand] = useState<unknown>(null)
  const [restock, setRestock] = useState<unknown>(null)
  const [dailyReport, setDailyReport] = useState<unknown>(null)
  const [monthlyReport, setMonthlyReport] = useState<unknown>(null)
  const [valuation, setValuation] = useState<unknown>(null)
  const [apiStatus, setApiStatus] = useState<ApiStatus>('loading')
  const [activeTab, setActiveTab] = useState('Overview')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [reportDate, setReportDate] = useState(() => new Date().toISOString().slice(0, 10))
  const [reportMonth, setReportMonth] = useState(() => new Date().toISOString().slice(0, 7))

  const loadData = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [health, productData, dashboardData] = await Promise.all([
        getJson<JsonRecord>('/health'),
        getJson<Product[]>('/products'),
        getJson<Dashboard>('/dashboard'),
      ])
      if (health.status !== 'ok') throw new Error('Backend health check failed')
      setProducts(Array.isArray(productData) ? productData : [])
      setDashboard(dashboardData)
      setApiStatus('online')

      const [demandData, restockData, valuationData] = await Promise.allSettled([
        getJson('/demand'),
        getJson('/restock/recommendations'),
        getJson('/reports/inventory-valuation'),
      ])
      if (demandData.status === 'fulfilled') setDemand(demandData.value)
      if (restockData.status === 'fulfilled') setRestock(restockData.value)
      if (valuationData.status === 'fulfilled') setValuation(valuationData.value)
    } catch (err) {
      setApiStatus('offline')
      setError(err instanceof Error ? err.message : 'Could not connect to Kuber API')
    } finally {
      setLoading(false)
    }
  }, [])

  const loadReports = useCallback(async () => {
    try {
      const [daily, monthly] = await Promise.allSettled([
        getJson(`/reports/daily?report_date=${reportDate}`),
        getJson(`/reports/monthly?year=${reportMonth.slice(0, 4)}&month=${Number(reportMonth.slice(5, 7))}`),
      ])
      if (daily.status === 'fulfilled') setDailyReport(daily.value)
      if (monthly.status === 'fulfilled') setMonthlyReport(monthly.value)
    } catch {
      // Reports are optional until their endpoints are available.
    }
  }, [reportDate, reportMonth])

  useEffect(() => { void loadData() }, [loadData])
  useEffect(() => { void loadReports() }, [loadReports])

  const nav = [
    { label: 'Overview', icon: Activity },
    { label: 'Stock', icon: Boxes },
    { label: 'Products', icon: Package },
    { label: 'Voice Assistant', icon: Mic },
    { label: 'Invoices', icon: Receipt },
    { label: 'Festival Studio', icon: Sparkles },
    { label: 'Customer Demand', icon: ShoppingBasket },
    { label: 'Restock & Reports', icon: ClipboardList },
  ]

  const lowStockCount = dashboard?.low_stock_count ?? products.filter(
    product => Number(product.current_stock) <= Number(product.minimum_stock)
  ).length
  const demandRows = findArray(demand, ['products', 'items', 'demands', 'records'])
  const restockRows = findArray(restock, ['recommendations', 'products', 'items'])
  const valuationRecord = asRecord(valuation)
  const inventoryValue = valuationRecord.total_value_of_priced_stock

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark">K</div><div><strong>Kuber</strong><small>SMART STOCK ASSISTANT</small></div></div>
        <div className="shop-switch"><span className="shop-avatar">KS</span><div><b>Demo Kirana Store</b><small>Owner workspace</small></div></div>
        <nav>{nav.map(item => { const Icon = item.icon; return <button key={item.label} className={activeTab === item.label ? 'nav-item active' : 'nav-item'} onClick={() => setActiveTab(item.label)}><Icon size={18}/>{item.label}</button> })}</nav>
        <div className="sidebar-bottom"><span className={`status-dot ${apiStatus}`}></span><span>{apiStatus === 'online' ? 'Connected to Kuber' : apiStatus === 'offline' ? 'Backend unavailable' : 'Checking connection'}</span></div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div><span className="eyebrow">KIRANA INVENTORY INTELLIGENCE</span><h1>{activeTab}</h1><p>Manage stock, understand demand, and plan smarter purchases.</p></div>
          <div className="top-actions"><span className={`connection ${apiStatus}`}>{apiStatus === 'online' ? <Wifi size={15}/> : <WifiOff size={15}/>} {apiStatus === 'online' ? 'System online' : apiStatus === 'offline' ? 'API unavailable' : 'Connecting'}</span><button className="icon-button" onClick={() => { void loadData(); void loadReports() }} title="Refresh" disabled={loading}><RefreshCw size={17} className={loading ? 'spin' : ''}/></button></div>
        </header>

        {error && <div className="error-banner"><AlertTriangle size={16}/>{error}. Check that Docker Compose is running, then refresh.</div>}

        {activeTab === 'Overview' && <>
          <section className="hero"><div><span className="hero-tag">VOICE-FIRST INVENTORY</span><h2>Your shop. Your stock.<br/><em>Just speak.</em></h2><p>Kuber helps you capture stock movements and customer demand through natural Hinglish conversations.</p><button className="voice-button" onClick={() => setActiveTab('Voice Assistant')}><Mic size={19}/> Start voice assistant</button></div><div className="hero-orb"><Mic size={58}/><span>VOICE</span></div></section>
          <section className="stats-grid">
            <StatCard label="Total products" value={dashboard?.product_count ?? (products.length || '—')} icon={<Package/>}/>
            <StatCard label="Low stock alerts" value={lowStockCount ?? '—'} icon={<AlertTriangle/>} warning/>
            <StatCard label="Inventory value" value={typeof inventoryValue === 'number' ? `₹${inventoryValue.toLocaleString('en-IN')}` : '—'} icon={<IndianRupee/>}/>
            <StatCard label="Unmet demand entries" value={displayValue(asRecord(demand).total_requests ?? (demandRows.length || '—'))} icon={<ShoppingBasket/>}/>
          </section>
          <section className="content-grid"><div className="panel"><div className="panel-heading"><div><h3>Stock overview</h3><p>Live inventory from PostgreSQL</p></div><button className="text-button" onClick={() => setActiveTab('Stock')}>View all</button></div><ProductTable products={products.slice(0, 6)}/></div><div className="panel"><div className="panel-heading"><div><h3>Needs attention</h3><p>Products at or below minimum level</p></div></div>{dashboard?.low_stock_products?.length ? dashboard.low_stock_products.map(product => <div className="alert-row" key={product.id}><span className="alert-icon"><AlertTriangle size={16}/></span><div><b>{product.name}</b><small>{product.current_stock} {product.unit} left · Minimum {product.minimum_stock}</small></div></div>) : <div className="empty">{apiStatus === 'online' ? 'No low-stock items.' : 'Waiting for backend connection.'}</div>}</div></section>
        </>}

        {activeTab === 'Stock' && <section className="panel"><div className="panel-heading"><div><h3>Product inventory</h3><p>Current quantities and minimum stock thresholds</p></div><span className="pill">{products.length} products</span></div><ProductTable products={products}/></section>}

        {activeTab === 'Products' && <ProductManagement products={products} onSaved={() => { void loadData(); void loadReports() }} />}

        {activeTab === 'Voice Assistant' && <VoiceAssistant products={products} onConfirmed={() => { void loadData(); void loadReports() }} />}

        {activeTab === 'Invoices' && <InvoicesHistory products={products} />}

        {activeTab === 'Festival Studio' && <FestivalMarketingStudio />}

        {activeTab === 'Customer Demand' && <section className="panel"><div className="panel-heading"><div><h3>Unmet customer demand</h3><p>Unavailable-product requests recorded without reducing stock</p></div><span className="pill">{displayValue(asRecord(demand).total_requests ?? demandRows.length)} requests</span></div><DataTable data={demand} preferredKeys={['products', 'items', 'demands', 'records']} emptyText="No unmet customer demand has been recorded yet."/></section>}

        {activeTab === 'Restock & Reports' && <>
          <section className="panel"><div className="panel-heading"><div><h3>Restock recommendations</h3><p>Based on minimum stock and repeated unmet demand</p></div><span className="pill">{restockRows.length} recommendations</span></div><DataTable data={restock} preferredKeys={['recommendations', 'products', 'items']} emptyText="No restock recommendations right now."/></section>
          <section className="report-grid">
            <div className="panel"><div className="panel-heading"><div><h3>Daily report</h3><p>Inventory activity for a selected date</p></div></div><label className="field-label">Report date</label><input className="date-input" type="date" value={reportDate} onChange={event => setReportDate(event.target.value)}/><ReportView data={dailyReport}/></div>
            <div className="panel"><div className="panel-heading"><div><h3>Monthly report</h3><p>Monthly stock and demand summary</p></div></div><label className="field-label">Report month</label><input className="date-input" type="month" value={reportMonth} onChange={event => setReportMonth(event.target.value)}/><ReportView data={monthlyReport}/></div>
          </section>
          <section className="panel valuation-panel"><div className="panel-heading"><div><h3>Inventory valuation</h3><p>Estimated value of stock with recorded purchase costs</p></div><TrendingUp size={20}/></div><ReportView data={valuation}/></section>
        </>}
        <footer>Kuber Round 2 · Live API-connected prototype · No external AI keys required</footer>
      </main>
    </div>
  )
}

function StatCard({ label, value, icon, warning = false }: { label: string; value: unknown; icon: React.ReactNode; warning?: boolean }) {
  return <div className={`stat-card ${warning ? 'warning' : ''}`}><span>{label}</span><strong>{displayValue(value)}</strong>{icon}</div>
}

function ProductTable({ products }: { products: Product[] }) {
  if (!products.length) return <div className="empty">No products loaded yet.</div>
  return <div className="table-wrap"><table><thead><tr><th>Product</th><th>Available stock</th><th>Minimum</th><th>Status</th></tr></thead><tbody>{products.map(product => { const low = Number(product.current_stock) <= Number(product.minimum_stock); return <tr key={product.id}><td><b>{product.name}</b><small>{product.aliases || '—'}</small></td><td>{displayValue(Number(product.current_stock))} {product.unit}</td><td>{displayValue(Number(product.minimum_stock))} {product.unit}</td><td><span className={low ? 'pill danger' : 'pill good'}>{low ? 'Low stock' : 'Healthy'}</span></td></tr> })}</tbody></table></div>
}

function DataTable({ data, preferredKeys, emptyText }: { data: unknown; preferredKeys: string[]; emptyText: string }) {
  const rows = findArray(data, preferredKeys).map(asRecord)
  if (!rows.length) return <div className="empty">{emptyText}</div>
  const columns = [...new Set(rows.flatMap(row => Object.keys(row)))].filter(key => !['id', 'product_id'].includes(key))
  return <div className="table-wrap"><table><thead><tr>{columns.map(key => <th key={key}>{titleCase(key)}</th>)}</tr></thead><tbody>{rows.map((row, index) => <tr key={String(row.id ?? row.product_id ?? index)}>{columns.map(key => <td key={key}>{displayValue(row[key])}</td>)}</tr>)}</tbody></table></div>
}

function ReportView({ data }: { data: unknown }) {
  const entries = flattenReport(data).filter(([, value]) => value !== null && value !== undefined)
  if (!entries.length) return <div className="empty compact">Report data will appear here when available.</div>
  return <div className="report-values">{entries.map(([key, value]) => <div className="report-value" key={key}><span>{titleCase(key.replace(/\./g, ' · '))}</span><b>{displayValue(value)}</b></div>)}</div>
}
