# Kuber Voice Interpretation patch

## Apply
1. Stop the containers:
   `docker compose down`
2. Extract this ZIP into your existing project folder, allowing it to merge/replace files.
3. Rebuild and start:
   `docker compose up -d --build`
4. Open Swagger:
   `http://127.0.0.1:8000/docs`

## Test
Use `POST /api/v1/voice/interpret` with:

{
  "transcript": "2 kilo chini, nahi dedh kilo chini, 2 Rin sabun aur 1 Bikaneri Bhujia",
  "action": "stock_out"
}

Expected: one Chini item at 1.5 kg, two Rin Soap units, and one Bikaneri Bhujia packet (assuming the seed aliases match those names).

Other action values: `stock_in`, `unmet_demand`.

IMPORTANT:
- This endpoint only interprets and proposes actions. It DOES NOT update stock.
- Product matching uses each product's `name` and comma/semicolon/pipe-separated aliases.
- Unknown or ambiguous products are flagged for verification.
- This is an initial deterministic MVP parser. Test with your actual seeded aliases and report any mismatch before adding the confirm/ledger endpoint.
