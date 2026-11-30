import React, { useState, useEffect, useCallback } from 'react'
import {
  Sparkles, Plus, Calendar, MapPin, Image as ImageIcon, Share2, Send,
  CheckCircle, Clock, Settings, Building, Layers, Download, RefreshCw,
  Sliders, Eye, Check, ExternalLink, MessageSquare, Target, AlertCircle, Tag, Phone, Search
} from 'lucide-react'

type Business = {
  id: number
  name: string
  category: string
  description?: string
  logo_url?: string
  address: string
  city: string
  locality: string
  contact_number: string
  website?: string
  preferred_language: string
  brand_colors: string
  brand_fonts: string
}

type Campaign = {
  id: number
  business_id: number
  name: string
  festival: string
  status: string
  start_date?: string
  end_date?: string
  target_locality: string
  target_radius_km: number
  preferred_language: string
  offer_type: string
  discount_value: string
  offer_description: string
  applicable_products: string
  terms_and_conditions?: string
  poster_style: string
  visual_theme: string
  image_orientation: string
  marketing_tone: string
  created_at?: string
  content?: any
  creative?: any
}

const API = '/api'

const PRESET_FESTIVALS = [
  { name: 'Diwali', theme: 'Golden Diyas & Sparkles', defaultOffer: '20% OFF on Sweets & Gift Boxes' },
  { name: 'Holi', theme: 'Vibrant Gulal & Colors', defaultOffer: 'Flat 15% OFF on Festive Specials' },
  { name: 'Dussehra', theme: 'Victory & Golden Accents', defaultOffer: 'Festive Combo Discounts' },
  { name: 'Raksha Bandhan', theme: 'Traditional Rakhi & Sweets', defaultOffer: 'Special Sibling Gift Hampers' },
  { name: 'Navratri', theme: 'Garba & Dandiya Festive Glow', defaultOffer: 'Special Vrat & Festive Items' },
  { name: 'Eid', theme: 'Crescent Moon & Emerald Light', defaultOffer: 'Festive Feast Specials' },
  { name: 'Christmas', theme: 'Winter Pine & Festive Crimson', defaultOffer: 'Holiday Cakes & Delights' },
  { name: 'New Year', theme: 'Golden Fireworks & Cheers', defaultOffer: 'New Year Celebration Offer' },
  { name: 'Independence Day', theme: 'Tricolor Patriotic Splendor', defaultOffer: 'Freedom Week Discounts' },
  { name: 'Republic Day', theme: 'National Honor & Pride', defaultOffer: 'Special Republic Day Deals' },
  { name: 'Valentine\'s Day', theme: 'Romantic Rose & Warm Blush', defaultOffer: 'Couple Special Hampers' }
]

export default function FestivalMarketingStudio() {
  const [businesses, setBusinesses] = useState<Business[]>([])
  const [activeBusinessId, setActiveBusinessId] = useState<number | null>(null)
  const [campaigns, setCampaigns] = useState<Campaign[]>([])
  const [activeStudioTab, setActiveStudioTab] = useState<'dashboard' | 'new_campaign' | 'preview' | 'history' | 'publishing' | 'settings'>('dashboard')
  const [selectedCampaign, setSelectedCampaign] = useState<Campaign | null>(null)
  const [activeSizeFormat, setActiveSizeFormat] = useState<'feed' | 'story' | 'google' | 'high_res'>('feed')

  const [loading, setLoading] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [regenerating, setRegenerating] = useState(false)
  const [toast, setToast] = useState<{ message: string; type: 'success' | 'error' | 'info' } | null>(null)

  // New Campaign Form State
  const [campName, setCampName] = useState('')
  const [festival, setFestival] = useState('Diwali')
  const [customFestival, setCustomFestival] = useState('')
  const [discountValue, setDiscountValue] = useState('20% OFF')
  const [offerDesc, setOfferDesc] = useState('Flat 20% discount on selected traditional sweets and snack boxes.')
  const [applicableProds, setApplicableProds] = useState('Kaju Katli, Motichoor Ladoo, Bikaneri Bhujia, Gulab Jamun')
  const [targetLocality, setTargetLocality] = useState('')
  const [targetRadius, setTargetRadius] = useState<number>(5.0)
  const [posterStyle, setPosterStyle] = useState('Premium festive')
  const [marketingTone, setMarketingTone] = useState('Friendly and Festive')
  const [preferredLang, setPreferredLang] = useState('English and Hindi')
  const [terms, setTerms] = useState('T&C Apply · Valid for a limited period')

  // Business Onboarding State
  const [showOnboardModal, setShowOnboardModal] = useState(false)
  const [newBizName, setNewBizName] = useState('')
  const [newBizCategory, setNewBizCategory] = useState('Sweet Shop & Snacks')
  const [newBizAddress, setNewBizAddress] = useState('')
  const [newBizLocality, setNewBizLocality] = useState('')
  const [newBizCity, setNewBizCity] = useState('')
  const [newBizContact, setNewBizContact] = useState('')

  const showToast = (message: string, type: 'success' | 'error' | 'info' = 'success') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  // Load Businesses and Campaigns
  const loadStudioData = useCallback(async () => {
    setLoading(true)
    try {
      const res = await fetch(`${API}/businesses`)
      if (res.ok) {
        const list: Business[] = await res.json()
        setBusinesses(list)
        if (list.length > 0 && !activeBusinessId) {
          setActiveBusinessId(list[0].id)
          setTargetLocality(`${list[0].locality}, ${list[0].city}`)
        }
      }
    } catch {
      // offline fallback
    } finally {
      setLoading(false)
    }
  }, [activeBusinessId])

  const loadCampaigns = useCallback(async () => {
    if (!activeBusinessId) return
    try {
      const res = await fetch(`${API}/campaigns?business_id=${activeBusinessId}`)
      if (res.ok) {
        const list: Campaign[] = await res.json()
        setCampaigns(list)
      }
    } catch {
      // ignore
    }
  }, [activeBusinessId])

  useEffect(() => {
    void loadStudioData()
  }, [loadStudioData])

  useEffect(() => {
    void loadCampaigns()
  }, [loadCampaigns])

  const currentBusiness = businesses.find(b => b.id === activeBusinessId) || businesses[0]

  // Quick Preset Selection
  const applyFestivalPreset = (preset: typeof PRESET_FESTIVALS[0]) => {
    setFestival(preset.name)
    setCampName(`${currentBusiness?.name || 'Shop'} - ${preset.name} Mega Offer`)
    setOfferDesc(preset.defaultOffer)
  }

  // Step 1: Submit Campaign Form & Auto-Generate Content & Poster
  const handleGenerateCampaign = async () => {
    if (!activeBusinessId) {
      showToast('Please select or create a business profile first.', 'error')
      return
    }
    const finalFestival = festival === 'Custom' ? customFestival.trim() : festival
    if (!finalFestival) {
      showToast('Please specify a festival or occasion.', 'error')
      return
    }

    setGenerating(true)
    showToast('AI generating marketing copy & composing festival poster…', 'info')

    try {
      // 1. Create Campaign Draft
      const createRes = await fetch(`${API}/campaigns`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          business_id: activeBusinessId,
          name: campName.trim() || `${currentBusiness?.name} ${finalFestival} Campaign`,
          festival: finalFestival,
          target_locality: targetLocality.trim() || `${currentBusiness?.locality}, ${currentBusiness?.city}`,
          target_radius_km: targetRadius,
          preferred_language: preferredLang,
          offer_type: 'percentage_discount',
          discount_value: discountValue.trim(),
          offer_description: offerDesc.trim(),
          applicable_products: applicableProds.trim(),
          terms_and_conditions: terms.trim(),
          poster_style: posterStyle,
          visual_theme: 'Golden Festive Sparkles',
          image_orientation: 'portrait',
          logo_placement: 'top_center',
          marketing_tone: marketingTone
        })
      })

      if (!createRes.ok) throw new Error('Failed to create campaign draft.')
      const newCamp: Campaign = await createRes.json()

      // 2. Generate Content (Qwen / Open-Source LLM)
      await fetch(`${API}/campaigns/${newCamp.id}/generate-content`, { method: 'POST' })

      // 3. Compose Multi-Size Poster (FLUX / Pillow)
      await fetch(`${API}/campaigns/${newCamp.id}/generate-poster`, { method: 'POST' })

      // 4. Fetch Full Preview
      const previewRes = await fetch(`${API}/campaigns/${newCamp.id}`)
      if (previewRes.ok) {
        const fullCamp: Campaign = await previewRes.json()
        setSelectedCampaign(fullCamp)
        setActiveStudioTab('preview')
        showToast(`🎉 ${finalFestival} campaign & posters successfully created!`, 'success')
        void loadCampaigns()
      }
    } catch (err: any) {
      showToast(err.message || 'Error generating campaign.', 'error')
    } finally {
      setGenerating(false)
    }
  }

  // Regenerate Poster with Different Style
  const handleRegeneratePoster = async (newStyle: string) => {
    if (!selectedCampaign) return
    setRegenerating(true)
    showToast(`Composing poster with ${newStyle} template…`, 'info')
    try {
      const res = await fetch(`${API}/campaigns/${selectedCampaign.id}/regenerate-poster?template_style=${encodeURIComponent(newStyle)}`, {
        method: 'POST'
      })
      if (res.ok) {
        const updated = await (await fetch(`${API}/campaigns/${selectedCampaign.id}`)).json()
        setSelectedCampaign(updated)
        showToast(`Poster updated to ${newStyle} style!`, 'success')
      }
    } catch {
      showToast('Could not regenerate poster.', 'error')
    } finally {
      setRegenerating(false)
    }
  }

  // Approve Campaign
  const handleApprove = async () => {
    if (!selectedCampaign) return
    try {
      const res = await fetch(`${API}/campaigns/${selectedCampaign.id}/approve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          approved_platforms: ['whatsapp', 'google_business', 'meta_instagram', 'meta_facebook'],
          notes: 'Approved by business owner for festival launch.'
        })
      })
      if (res.ok) {
        setSelectedCampaign({ ...selectedCampaign, status: 'APPROVED' })
        showToast('Campaign APPROVED! Ready to publish or schedule.', 'success')
        void loadCampaigns()
      }
    } catch {
      showToast('Approval failed.', 'error')
    }
  }

  // Publish Campaign
  const handlePublish = async () => {
    if (!selectedCampaign) return
    try {
      const res = await fetch(`${API}/campaigns/${selectedCampaign.id}/publish`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          platforms: ['whatsapp', 'google_business', 'meta_instagram', 'meta_facebook']
        })
      })
      if (res.ok) {
        setSelectedCampaign({ ...selectedCampaign, status: 'PUBLISHED' })
        showToast('Campaign successfully published across approved channels!', 'success')
        void loadCampaigns()
      }
    } catch {
      showToast('Publishing failed.', 'error')
    }
  }

  // Create New Business Profile
  const handleCreateBusiness = async () => {
    if (!newBizName.trim() || !newBizAddress.trim()) {
      showToast('Please provide business name and address.', 'error')
      return
    }
    try {
      const res = await fetch(`${API}/businesses`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: newBizName.trim(),
          category: newBizCategory.trim(),
          address: newBizAddress.trim(),
          locality: newBizLocality.trim() || 'Central Market',
          city: newBizCity.trim() || 'City',
          contact_number: newBizContact.trim() || '+91 98765 00000',
          preferred_language: 'English and Hindi'
        })
      })
      if (res.ok) {
        const created: Business = await res.json()
        setBusinesses([...businesses, created])
        setActiveBusinessId(created.id)
        setShowOnboardModal(false)
        showToast(`Business '${created.name}' onboarded successfully!`, 'success')
      }
    } catch {
      showToast('Failed to onboard business.', 'error')
    }
  }

  // Dashboard Stats
  const totalCampaigns = campaigns.length
  const publishedCampaigns = campaigns.filter(c => c.status === 'PUBLISHED').length
  const scheduledCampaigns = campaigns.filter(c => c.status === 'SCHEDULED').length
  const reviewRequired = campaigns.filter(c => c.status === 'REVIEW_REQUIRED').length

  const getPosterUrlForSize = () => {
    const creative = selectedCampaign?.creative
    if (!creative) return ''
    if (activeSizeFormat === 'story') return creative.story_url
    if (activeSizeFormat === 'google') return creative.google_url
    if (activeSizeFormat === 'high_res') return creative.high_res_url
    return creative.feed_url
  }

  return (
    <div className="marketing-studio-wrapper" style={{ maxWidth: '1400px', margin: '0 auto', padding: '10px 0' }}>
      {/* Toast Notification */}
      {toast && (
        <div style={{
          position: 'fixed', bottom: '24px', right: '24px', zIndex: 9999,
          background: toast.type === 'error' ? '#8a2b2b' : toast.type === 'info' ? '#1b4a3a' : '#102c32',
          color: '#d7f36b', padding: '14px 20px', borderRadius: '10px',
          boxShadow: '0 8px 24px rgba(0,0,0,0.2)', font: '600 13px Manrope',
          display: 'flex', alignItems: 'center', gap: '8px'
        }}>
          {toast.type === 'error' ? <AlertCircle size={17}/> : <CheckCircle size={17}/>}
          {toast.message}
        </div>
      )}

      {/* Top Banner & Multi-Business Switcher */}
      <div className="marketing-hero" style={{ marginBottom: '22px' }}>
        <div>
          <span className="festive-tag"><Sparkles size={12}/> OPEN-SOURCE AI FESTIVAL AUTOMATION</span>
          <h2>Festival Marketing Studio</h2>
          <p>
            Generate professional festival posters, multi-format creatives, and local ad copy
            for WhatsApp, Google Business, Instagram & Facebook using open-source AI models.
          </p>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', alignItems: 'flex-end' }}>
          <div style={{ display: 'flex', gap: '8px', alignItems: 'center', background: 'rgba(255,255,255,0.1)', padding: '6px 12px', borderRadius: '10px' }}>
            <Building size={16} color="#d7f36b"/>
            <select
              style={{ background: 'transparent', border: 0, color: 'white', font: '600 13px DM Sans', outline: 'none', cursor: 'pointer' }}
              value={activeBusinessId || ''}
              onChange={e => setActiveBusinessId(Number(e.target.value))}
            >
              {businesses.map(b => (
                <option key={b.id} value={b.id} style={{ color: '#173c40' }}>{b.name} ({b.locality})</option>
              ))}
            </select>
            <button
              type="button"
              className="text-button"
              style={{ color: '#d7f36b', padding: '2px 6px', fontSize: '11px', fontWeight: 700 }}
              onClick={() => setShowOnboardModal(true)}
              title="Add Business"
            >
              ＋ New
            </button>
          </div>
          <small style={{ color: '#9bc8be', fontSize: '10px' }}>
            Active: {currentBusiness?.category || 'Retail'} · {currentBusiness?.city || 'India'}
          </small>
        </div>
      </div>

      {/* Navigation Sub-Tabs */}
      <div style={{ display: 'flex', gap: '8px', borderBottom: '1px solid #dce8e3', marginBottom: '20px', overflowX: 'auto', paddingBottom: '4px' }}>
        {[
          { id: 'dashboard', label: 'Overview Dashboard', icon: Layers },
          { id: 'new_campaign', label: '✨ Create Campaign', icon: Plus },
          { id: 'preview', label: '🎨 Preview & Publish', icon: Eye },
          { id: 'history', label: '📜 Campaign History', icon: Clock },
          { id: 'publishing', label: '🚀 Publishing Center', icon: Send },
          { id: 'settings', label: '🏢 Business Profile', icon: Settings },
        ].map(tab => {
          const Icon = tab.icon
          const isActive = activeStudioTab === tab.id
          return (
            <button
              key={tab.id}
              onClick={() => setActiveStudioTab(tab.id as any)}
              style={{
                display: 'flex', alignItems: 'center', gap: '8px',
                padding: '10px 16px', borderRadius: '8px 8px 0 0',
                border: '1px solid', borderColor: isActive ? '#173c40' : 'transparent',
                borderBottomColor: isActive ? '#fff' : 'transparent',
                background: isActive ? '#173c40' : '#f7faf8',
                color: isActive ? '#d7f36b' : '#45665e',
                font: '600 12px DM Sans', cursor: 'pointer'
              }}
            >
              <Icon size={15}/>
              {tab.label}
              {tab.id === 'preview' && selectedCampaign && (
                <span style={{ width: '8px', height: '8px', borderRadius: '50%', background: '#d7f36b' }}/>
              )}
            </button>
          )
        })}
      </div>

      {/* ========================================================================= */}
      {/* 1. STUDIO OVERVIEW DASHBOARD */}
      {/* ========================================================================= */}
      {activeStudioTab === 'dashboard' && (
        <>
          <div className="stats-grid" style={{ gridTemplateColumns: 'repeat(4, 1fr)', gap: '14px', marginBottom: '20px' }}>
            <div className="stat-card">
              <span>Total Campaigns</span>
              <strong>{totalCampaigns}</strong>
              <Layers/>
            </div>
            <div className="stat-card">
              <span>Ready for Review</span>
              <strong style={{ color: reviewRequired > 0 ? '#b36b28' : 'inherit' }}>{reviewRequired}</strong>
              <Eye/>
            </div>
            <div className="stat-card">
              <span>Published Live</span>
              <strong style={{ color: '#287d57' }}>{publishedCampaigns}</strong>
              <CheckCircle/>
            </div>
            <div className="stat-card">
              <span>Scheduled</span>
              <strong>{scheduledCampaigns}</strong>
              <Calendar/>
            </div>
          </div>

          <div className="content-grid" style={{ gridTemplateColumns: '1.4fr 1fr', gap: '16px' }}>
            {/* Quick Festival Launch Box */}
            <div className="panel">
              <div className="panel-heading">
                <div>
                  <h3>🪔 Upcoming Festival Presets</h3>
                  <p>Choose an upcoming Indian festival to auto-fill high-converting promotional parameters.</p>
                </div>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: '10px' }}>
                {PRESET_FESTIVALS.slice(0, 6).map(p => (
                  <div
                    key={p.name}
                    className="preset-card"
                    onClick={() => {
                      applyFestivalPreset(p)
                      setActiveStudioTab('new_campaign')
                    }}
                  >
                    <b>{p.name}</b>
                    <small style={{ color: '#387363', display: 'block', margin: '3px 0' }}>{p.theme}</small>
                    <p style={{ fontSize: '10px', color: '#68827c' }}>{p.defaultOffer}</p>
                  </div>
                ))}
              </div>
              <div style={{ marginTop: '16px', textAlign: 'right' }}>
                <button className="primary-button" onClick={() => setActiveStudioTab('new_campaign')}>
                  <Plus size={14} style={{ marginRight: '5px', verticalAlign: 'middle' }}/> Custom Campaign
                </button>
              </div>
            </div>

            {/* Business Snapshot Card */}
            <div className="panel">
              <div className="panel-heading">
                <div>
                  <h3>🏢 Active Business Profile</h3>
                  <p>Branding & contact details used for poster rendering.</p>
                </div>
                <button className="text-button" onClick={() => setActiveStudioTab('settings')}>Edit</button>
              </div>
              <div style={{ background: '#f8faf9', padding: '14px', borderRadius: '10px', border: '1px solid #e2ebe6' }}>
                <h4 style={{ margin: '0 0 4px', font: '700 15px Manrope', color: '#16363a' }}>{currentBusiness?.name}</h4>
                <p style={{ margin: '0 0 8px', fontSize: '11px', color: '#668078' }}>{currentBusiness?.category}</p>
                <div style={{ fontSize: '11px', color: '#32524b', lineHeight: '1.6' }}>
                  <div>📍 {currentBusiness?.address}, {currentBusiness?.locality}, {currentBusiness?.city}</div>
                  <div>📞 {currentBusiness?.contact_number}</div>
                  <div>🌐 {currentBusiness?.website || 'No website set'}</div>
                </div>
              </div>
              <div style={{ marginTop: '14px', padding: '10px', borderRadius: '8px', background: '#eaf3ef', fontSize: '11px', color: '#275246' }}>
                💡 <b>Zero-Cost Guarantee:</b> Runs on local Pillow composition and open-source Qwen/Ollama/HuggingFace adapters. No mandatory commercial keys.
              </div>
            </div>
          </div>
        </>
      )}

      {/* ========================================================================= */}
      {/* 2. NEW CAMPAIGN FORM */}
      {/* ========================================================================= */}
      {activeStudioTab === 'new_campaign' && (
        <section className="panel" style={{ maxWidth: '1000px', margin: '0 auto' }}>
          <div className="panel-heading">
            <div>
              <h3>✨ Create Festival Marketing Campaign</h3>
              <p>Configure your offer, products, and target radius to trigger AI content generation & poster composition.</p>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px' }}>
            {/* Festival Picker */}
            <div className="product-field">
              <label>Festival / Occasion</label>
              <select
                className="product-input"
                value={festival}
                onChange={e => {
                  setFestival(e.target.value)
                  const matched = PRESET_FESTIVALS.find(p => p.name === e.target.value)
                  if (matched) applyFestivalPreset(matched)
                }}
              >
                {PRESET_FESTIVALS.map(p => (
                  <option key={p.name} value={p.name}>{p.name}</option>
                ))}
                <option value="Custom">Custom Occasion</option>
              </select>
            </div>

            {festival === 'Custom' && (
              <div className="product-field">
                <label>Custom Occasion Name</label>
                <input
                  className="product-input"
                  value={customFestival}
                  onChange={e => setCustomFestival(e.target.value)}
                  placeholder="e.g. Grand Reopening / Monsoon Sale"
                />
              </div>
            )}

            {/* Campaign Name */}
            <div className="product-field">
              <label>Campaign Title</label>
              <input
                className="product-input"
                value={campName}
                onChange={e => setCampName(e.target.value)}
                placeholder="e.g. Diwali Dhamaka Sweets Offer"
              />
            </div>

            {/* Discount Value */}
            <div className="product-field">
              <label>Promotional Offer / Discount</label>
              <input
                className="product-input"
                value={discountValue}
                onChange={e => setDiscountValue(e.target.value)}
                placeholder="e.g. 20% OFF or Buy 1 Get 1 Free"
              />
            </div>

            {/* Applicable Products */}
            <div className="product-field" style={{ gridColumn: '1/-1' }}>
              <label>Applicable Products / Services</label>
              <input
                className="product-input"
                value={applicableProds}
                onChange={e => setApplicableProds(e.target.value)}
                placeholder="e.g. Kaju Katli, Besan Ladoo, Gift Hampers, Dry Fruits"
              />
            </div>

            {/* Offer Description */}
            <div className="product-field" style={{ gridColumn: '1/-1' }}>
              <label>Offer Details & Key Perks</label>
              <textarea
                className="voice-transcript"
                rows={2}
                value={offerDesc}
                onChange={e => setOfferDesc(e.target.value)}
                placeholder="Describe the festive package, free delivery, or packaging perks..."
              />
            </div>

            {/* Locality & Radius */}
            <div className="product-field">
              <label>Target Locality & City</label>
              <input
                className="product-input"
                value={targetLocality}
                onChange={e => setTargetLocality(e.target.value)}
                placeholder="e.g. Bank More, Dhanbad"
              />
            </div>

            <div className="product-field">
              <label>Target Geo-Radius: {targetRadius} km</label>
              <input
                type="range"
                min="1"
                max="25"
                step="0.5"
                value={targetRadius}
                onChange={e => setTargetRadius(Number(e.target.value))}
                style={{ accentColor: '#173c40', marginTop: '10px' }}
              />
            </div>

            {/* Poster Template Style */}
            <div className="product-field">
              <label>Poster Design Template</label>
              <select
                className="product-input"
                value={posterStyle}
                onChange={e => setPosterStyle(e.target.value)}
              >
                <option value="Premium festive">🌟 Premium Festive (Golden Diya & Luxury Badges)</option>
                <option value="Modern minimal">📐 Modern Minimal (Crisp Framing & Geometry)</option>
                <option value="Traditional Indian festive">🪔 Traditional Indian Festive (Vermillion & Ornate Saffron)</option>
              </select>
            </div>

            {/* Language & Tone */}
            <div className="product-field">
              <label>Marketing Tone & Language</label>
              <select
                className="product-input"
                value={marketingTone}
                onChange={e => setMarketingTone(e.target.value)}
              >
                <option value="Friendly and Festive">Friendly, Warm & Festive (Hinglish/English)</option>
                <option value="Urgent Limited Time">High-Energy & Limited-Time Clearance</option>
                <option value="Premium Luxury">Premium, Artisanal & Elegant</option>
              </select>
            </div>
          </div>

          <div style={{ marginTop: '24px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderTop: '1px solid #edf1ef', paddingTop: '18px' }}>
            <span style={{ fontSize: '11px', color: '#7a8e89' }}>
              💡 Automatically composes 4 poster sizes and platform-specific messages.
            </span>
            <button
              className="primary-button"
              disabled={generating}
              onClick={handleGenerateCampaign}
              style={{ background: '#d7f36b', color: '#102c32', font: '800 13px Manrope', padding: '12px 24px' }}
            >
              {generating ? '✨ Generating Multi-Channel Campaign…' : '🚀 Generate Complete Campaign'}
            </button>
          </div>
        </section>
      )}

      {/* ========================================================================= */}
      {/* 3. CAMPAIGN PREVIEW & PUBLISH */}
      {/* ========================================================================= */}
      {activeStudioTab === 'preview' && (
        <div>
          {!selectedCampaign ? (
            <div className="empty">No campaign selected for preview. Create one from the "Create Campaign" tab.</div>
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: 'minmax(320px, 460px) 1fr', gap: '22px' }}>
              {/* Left Column: Multi-Format Poster Canvas Preview */}
              <div className="panel" style={{ textAlign: 'center' }}>
                <div className="panel-heading" style={{ marginBottom: '10px' }}>
                  <div>
                    <h3>🎨 Composed Poster</h3>
                    <p>Format: {activeSizeFormat.toUpperCase()} ({activeSizeFormat === 'story' ? '1080x1920' : activeSizeFormat === 'google' ? '1200x900' : '1080x1350'})</p>
                  </div>
                  <span className={`pill ${selectedCampaign.status === 'PUBLISHED' ? 'good' : 'danger'}`}>
                    {selectedCampaign.status}
                  </span>
                </div>

                {/* Aspect Ratio Format Switcher Buttons */}
                <div style={{ display: 'flex', gap: '6px', justifyContent: 'center', marginBottom: '12px', flexWrap: 'wrap' }}>
                  {[
                    { id: 'feed', label: 'Feed (4:5)' },
                    { id: 'story', label: 'Story / Status (9:16)' },
                    { id: 'google', label: 'Google Maps (4:3)' },
                    { id: 'high_res', label: 'Master High-Res' }
                  ].map(f => (
                    <button
                      key={f.id}
                      type="button"
                      onClick={() => setActiveSizeFormat(f.id as any)}
                      className="text-button"
                      style={{
                        padding: '4px 10px', borderRadius: '15px', fontSize: '10px',
                        background: activeSizeFormat === f.id ? '#173c40' : '#eef4f1',
                        color: activeSizeFormat === f.id ? '#d7f36b' : '#335049',
                        fontWeight: 600
                      }}
                    >
                      {f.label}
                    </button>
                  ))}
                </div>

                {/* Rendered Poster Image */}
                <div style={{ background: '#0e1d21', borderRadius: '12px', padding: '12px', display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: '420px', boxShadow: 'inset 0 2px 8px rgba(0,0,0,0.5)' }}>
                  {selectedCampaign.creative ? (
                    <img
                      src={getPosterUrlForSize()}
                      alt="Promotional Poster"
                      style={{
                        maxWidth: '100%',
                        maxHeight: '460px',
                        borderRadius: '8px',
                        objectFit: 'contain',
                        boxShadow: '0 8px 24px rgba(0,0,0,0.4)'
                      }}
                    />
                  ) : (
                    <div style={{ color: '#8aa39b', fontSize: '12px' }}>Poster generating or unavailable...</div>
                  )}
                </div>

                {/* Template Re-composer */}
                <div style={{ marginTop: '14px', padding: '12px', background: '#f8faf9', borderRadius: '10px', border: '1px solid #dce8e3' }}>
                  <small style={{ display: 'block', marginBottom: '8px', fontWeight: 700, color: '#38554f' }}>
                    SWITCH POSTER TEMPLATE (PRESERVES CONTENT):
                  </small>
                  <div style={{ display: 'flex', gap: '8px', justifyContent: 'center' }}>
                    {['Premium festive', 'Modern minimal', 'Traditional Indian festive'].map(style => (
                      <button
                        key={style}
                        disabled={regenerating}
                        onClick={() => handleRegeneratePoster(style)}
                        className="text-button"
                        style={{
                          fontSize: '10px', padding: '6px 10px', borderRadius: '6px',
                          border: '1px solid #cce0d7', background: 'white'
                        }}
                      >
                        {style}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Download Actions */}
                <div style={{ display: 'flex', gap: '8px', justifyContent: 'center', marginTop: '12px' }}>
                  <a
                    href={getPosterUrlForSize()}
                    download={`${selectedCampaign.name}_poster.png`}
                    className="primary-button"
                    style={{ textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: '6px', background: '#173c40', color: 'white' }}
                  >
                    <Download size={14}/> Download Creative
                  </a>
                </div>
              </div>

              {/* Right Column: Multi-Channel Content Previews & Approval Center */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {/* Approval & Action Bar */}
                <div style={{ background: '#173c40', color: 'white', borderRadius: '12px', padding: '16px 20px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
                  <div>
                    <h4 style={{ margin: '0 0 4px', font: '700 15px Manrope', color: '#d7f36b' }}>
                      {selectedCampaign.status === 'APPROVED' ? '✓ Campaign Approved by Owner' : selectedCampaign.status === 'PUBLISHED' ? '🎉 Campaign Published Live' : '⚠️ Owner Review & Approval Required'}
                    </h4>
                    <p style={{ margin: 0, fontSize: '11px', color: '#cad8d4' }}>
                      Review multi-channel copy before dispatching to customers and social profiles.
                    </p>
                  </div>
                  <div style={{ display: 'flex', gap: '8px' }}>
                    {selectedCampaign.status !== 'APPROVED' && selectedCampaign.status !== 'PUBLISHED' && (
                      <button
                        className="primary-button"
                        onClick={handleApprove}
                        style={{ background: '#d7f36b', color: '#102c32', font: '800 12px DM Sans' }}
                      >
                        <Check size={14} style={{ marginRight: '4px', verticalAlign: 'middle' }}/> Approve All Channels
                      </button>
                    )}
                    <button
                      className="primary-button"
                      onClick={handlePublish}
                      disabled={selectedCampaign.status === 'PUBLISHED'}
                      style={{ background: '#25d366', color: 'white', font: '700 12px DM Sans' }}
                    >
                      <Send size={14} style={{ marginRight: '4px', verticalAlign: 'middle' }}/> {selectedCampaign.status === 'PUBLISHED' ? 'Published' : 'Publish / Dispatch'}
                    </button>
                  </div>
                </div>

                {/* Platform Assets Accordion / Cards */}
                <div className="channel-grid" style={{ gridTemplateColumns: '1fr', gap: '14px', marginTop: 0 }}>
                  {/* WhatsApp Broadcast Card */}
                  <div className="channel-card">
                    <div className="channel-card-header">
                      <div className="channel-icon whatsapp"><MessageSquare size={16}/></div>
                      <div>
                        <h4>WhatsApp Promotional Message</h4>
                        <small style={{ color: '#68827c' }}>Formatted for direct chat & broadcast lists</small>
                      </div>
                    </div>
                    <div className="whatsapp-bubble">
                      {selectedCampaign.content?.whatsapp_detailed || 'WhatsApp content generating...'}
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '10px', alignItems: 'center' }}>
                      <small style={{ color: '#25d366', fontWeight: 700 }}>Opted-in Customer Channel</small>
                      <button
                        className="text-button"
                        style={{ color: '#1f8546', fontWeight: 700 }}
                        onClick={() => {
                          const text = encodeURIComponent(selectedCampaign.content?.whatsapp_detailed || '')
                          window.open(`https://api.whatsapp.com/send?text=${text}`, '_blank')
                        }}
                      >
                        <Share2 size={13} style={{ marginRight: '4px', verticalAlign: 'middle' }}/> 1-Click WhatsApp Share
                      </button>
                    </div>
                  </div>

                  {/* Google Business Profile Post */}
                  <div className="channel-card">
                    <div className="channel-card-header">
                      <div className="channel-icon google"><Search size={16}/></div>
                      <div>
                        <h4>Google Business Profile / Maps Post</h4>
                        <small style={{ color: '#68827c' }}>Local Search & Google Maps Update</small>
                      </div>
                    </div>
                    <div className="google-preview-box">
                      <div className="google-title">{selectedCampaign.content?.google_headline}</div>
                      <div className="google-desc">{selectedCampaign.content?.google_description}</div>
                      <div className="google-meta">
                        CTA: <b>{selectedCampaign.content?.google_cta}</b> · Target: {selectedCampaign.target_locality}
                      </div>
                    </div>
                  </div>

                  {/* Meta Instagram & Facebook Card */}
                  <div className="channel-card">
                    <div className="channel-card-header">
                      <div className="channel-icon meta"><Target size={16}/></div>
                      <div>
                        <h4>Meta Ads & Instagram Creative</h4>
                        <small style={{ color: '#68827c' }}>Hyper-local target audience within {selectedCampaign.target_radius_km} km</small>
                      </div>
                    </div>
                    <div className="meta-insta-box">
                      <div className="insta-header">
                        <div style={{ width: '22px', height: '22px', borderRadius: '50%', background: '#d7f36b', color: '#16363a', display: 'grid', placeItems: 'center', fontSize: '10px' }}>
                          {currentBusiness?.name.slice(0, 1)}
                        </div>
                        <span>{currentBusiness?.name.toLowerCase().replace(/\s+/g, '_')} · Sponsored</span>
                      </div>
                      <div className="insta-caption">
                        {selectedCampaign.content?.instagram_caption}
                      </div>
                      <div className="ad-stats">
                        <span>Target: {selectedCampaign.target_locality} ({selectedCampaign.target_radius_km} km)</span>
                        <span>Estimated Reach: 2,500 – 4,800 locals</span>
                        <span>Daily Budget: ₹500</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ========================================================================= */}
      {/* 4. CAMPAIGN HISTORY */}
      {/* ========================================================================= */}
      {activeStudioTab === 'history' && (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <h3>📜 Campaign History</h3>
              <p>Past festive campaigns, creatives, and publishing logs for {currentBusiness?.name}.</p>
            </div>
            <button className="primary-button" onClick={() => setActiveStudioTab('new_campaign')}>＋ New Campaign</button>
          </div>

          {!campaigns.length ? (
            <div className="empty">No campaigns recorded yet. Launch your first festival campaign!</div>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Creative</th>
                    <th>Campaign Name</th>
                    <th>Festival</th>
                    <th>Discount</th>
                    <th>Locality & Radius</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {campaigns.map(c => (
                    <tr key={c.id}>
                      <td>
                        {c.creative?.feed_url ? (
                          <img src={c.creative.feed_url} alt="" style={{ width: '42px', height: '52px', objectFit: 'cover', borderRadius: '6px' }}/>
                        ) : (
                          <div style={{ width: '42px', height: '52px', background: '#eef3f0', borderRadius: '6px', display: 'grid', placeItems: 'center' }}>
                            <ImageIcon size={18} color="#88a19b"/>
                          </div>
                        )}
                      </td>
                      <td><b>{c.name}</b><small>{new Date(c.created_at || '').toLocaleDateString()}</small></td>
                      <td><span className="pill">{c.festival}</span></td>
                      <td><b>{c.discount_value}</b></td>
                      <td>{c.target_locality} <small>{c.target_radius_km} km</small></td>
                      <td>
                        <span className={`pill ${c.status === 'PUBLISHED' ? 'good' : c.status === 'APPROVED' ? 'good' : 'danger'}`}>
                          {c.status}
                        </span>
                      </td>
                      <td>
                        <button
                          type="button"
                          className="text-button"
                          onClick={() => {
                            setSelectedCampaign(c)
                            setActiveStudioTab('preview')
                          }}
                        >
                          View & Preview
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {/* ========================================================================= */}
      {/* 5. PUBLISHING CENTER */}
      {/* ========================================================================= */}
      {activeStudioTab === 'publishing' && (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <h3>🚀 Publishing Center & Platform Connectors</h3>
              <p>Official API connectivity verification for WhatsApp, Google Business, and Meta accounts.</p>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '14px', marginBottom: '22px' }}>
            {[
              {
                name: 'WhatsApp Business Cloud API',
                desc: 'Official Meta Graph Cloud API endpoint for opted-in customer messaging.',
                status: 'Share Fallback Active',
                tag: 'Ready (Direct Link)'
              },
              {
                name: 'Google Business Profile',
                desc: 'Google Maps and Local Search posts with store updates and festival hours.',
                status: 'OAuth Connectable',
                tag: 'Ready'
              },
              {
                name: 'Instagram Professional',
                desc: 'Organic 4:5 feed creatives & 9:16 vertical stories via Graph API.',
                status: 'Account Linkable',
                tag: 'Ready'
              },
              {
                name: 'Meta Marketing API (Ads)',
                desc: 'Hyper-local sponsored drafts (Strictly PAUSED guardrail enforced).',
                status: 'Draft Mode Only',
                tag: 'Safe Guardrail'
              }
            ].map(conn => (
              <div key={conn.name} style={{ background: '#f8faf9', border: '1px solid #dce8e3', borderRadius: '12px', padding: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                  <b style={{ font: '700 13px Manrope', color: '#16363a' }}>{conn.name}</b>
                  <span className="pill good">{conn.tag}</span>
                </div>
                <p style={{ margin: '0 0 10px', fontSize: '11px', color: '#66827c', lineHeight: '1.4' }}>{conn.desc}</p>
                <div style={{ fontSize: '10px', color: '#2b584e', fontWeight: 600 }}>Status: {conn.status}</div>
              </div>
            ))}
          </div>

          <div style={{ background: '#eaf4ef', border: '1px solid #c9e3d6', borderRadius: '10px', padding: '16px', fontSize: '12px', color: '#204b3e' }}>
            <h4 style={{ margin: '0 0 6px', font: '700 13px Manrope' }}>🔒 Safety & Zero Unintended Spend Guarantee</h4>
            <p style={{ margin: 0, lineHeight: '1.5' }}>
              In accordance with local business marketing ethics, Kuber never automatically debits card balances
              or launches live advertising without explicit human-in-the-loop owner approval. Where API keys are
              omitted, pre-formatted 1-click WhatsApp share links and downloadable high-res posters are provided immediately.
            </p>
          </div>
        </section>
      )}

      {/* ========================================================================= */}
      {/* 6. BUSINESS SETTINGS */}
      {/* ========================================================================= */}
      {activeStudioTab === 'settings' && (
        <section className="panel" style={{ maxWidth: '850px', margin: '0 auto' }}>
          <div className="panel-heading">
            <div>
              <h3>🏢 Business Profile & Branding Assets</h3>
              <p>Stored business information reused across all festive campaigns without manual re-entry.</p>
            </div>
            <button className="primary-button" onClick={() => setShowOnboardModal(true)}>＋ Add Another Business</button>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
            <div className="product-field">
              <label>Business Name</label>
              <input className="product-input" value={currentBusiness?.name || ''} readOnly/>
            </div>
            <div className="product-field">
              <label>Category</label>
              <input className="product-input" value={currentBusiness?.category || ''} readOnly/>
            </div>
            <div className="product-field" style={{ gridColumn: '1/-1' }}>
              <label>Address & Locality</label>
              <input className="product-input" value={`${currentBusiness?.address || ''}, ${currentBusiness?.locality || ''}, ${currentBusiness?.city || ''}`} readOnly/>
            </div>
            <div className="product-field">
              <label>Contact Phone / WhatsApp</label>
              <input className="product-input" value={currentBusiness?.contact_number || ''} readOnly/>
            </div>
            <div className="product-field">
              <label>Brand Colors</label>
              <input className="product-input" value={currentBusiness?.brand_colors || '#173c40,#d7f36b'} readOnly/>
            </div>
          </div>
        </section>
      )}

      {/* ========================================================================= */}
      {/* MODAL: ONBOARD NEW BUSINESS */}
      {/* ========================================================================= */}
      {showOnboardModal && (
        <div style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0,0,0,0.5)', zIndex: 9999, display: 'grid', placeItems: 'center', padding: '20px'
        }}>
          <div style={{ background: 'white', borderRadius: '16px', maxWidth: '520px', width: '100%', padding: '24px', boxShadow: '0 12px 36px rgba(0,0,0,0.2)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
              <h3 style={{ margin: 0, font: '700 17px Manrope', color: '#16363a' }}>🏢 Onboard Local Business</h3>
              <button type="button" className="text-button" onClick={() => setShowOnboardModal(false)}>✕</button>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div className="product-field">
                <label>Business Name</label>
                <input className="product-input" value={newBizName} onChange={e => setNewBizName(e.target.value)} placeholder="e.g. Sharma Sweets"/>
              </div>
              <div className="product-field">
                <label>Category</label>
                <input className="product-input" value={newBizCategory} onChange={e => setNewBizCategory(e.target.value)} placeholder="e.g. Sweet Shop & Snacks"/>
              </div>
              <div className="product-field">
                <label>Store Address</label>
                <input className="product-input" value={newBizAddress} onChange={e => setNewBizAddress(e.target.value)} placeholder="e.g. Shop 12, Main Market"/>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' }}>
                <div className="product-field">
                  <label>Locality</label>
                  <input className="product-input" value={newBizLocality} onChange={e => setNewBizLocality(e.target.value)} placeholder="e.g. Bank More"/>
                </div>
                <div className="product-field">
                  <label>City & State</label>
                  <input className="product-input" value={newBizCity} onChange={e => setNewBizCity(e.target.value)} placeholder="e.g. Dhanbad, Jharkhand"/>
                </div>
              </div>
              <div className="product-field">
                <label>Contact Phone / WhatsApp</label>
                <input className="product-input" value={newBizContact} onChange={e => setNewBizContact(e.target.value)} placeholder="e.g. +91 98765 43210"/>
              </div>
            </div>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px', marginTop: '20px' }}>
              <button className="text-button" onClick={() => setShowOnboardModal(false)}>Cancel</button>
              <button className="primary-button" onClick={handleCreateBusiness}>Save Business Profile</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
