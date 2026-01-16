# Claude Code Mission: V2 Finalization

> **ინსტრუქცია:** შეასრულე ქვემოთ მოცემული 3 დავალება რიგ-რიგობით

---

## 🎯 დავალება #1: Test #5 Memory Fix (პრიორიტეტი: მაღალი)

### პრობლემა:
`responder.py`-ში conversation history არ გადაეცემა Gemini prompt-ს სწორად.

### გასაკეთებელი:
1. შეამოწმე `graph/nodes/responder.py` → `generate_intelligent_product_response()`
2. შეამოწმე `generate_intelligent_general_response()`
3. დარწმუნდი რომ `conversation_history` სწორად ფორმატირდება prompt-ში

### ტესტირება:
```bash
# Step 1 - დიაბეტის ხსენება
curl -X POST http://localhost:8080/chat/v2 \
  -H "Content-Type: application/json" \
  -d '{"user_id":"memory_test","message":"გამარჯობა, მაქვს დიაბეტი და მინდა ვარჯიშის დაწყება."}'

# Step 2 - პროდუქტების კითხვა
curl -X POST http://localhost:8080/chat/v2 \
  -H "Content-Type: application/json" \
  -d '{"user_id":"memory_test","message":"რა გაქვთ?"}'

# Step 3 - უნდა ახსოვდეს დიაბეტი!
curl -X POST http://localhost:8080/chat/v2 \
  -H "Content-Type: application/json" \
  -d '{"user_id":"memory_test","message":"რომელი მირჩევ ჩემთვის?"}'
```

### წარმატების კრიტერიუმი:
Step 3 პასუხში უნდა იყოს "დიაბეტ" სიტყვა

---

## 🎯 დავალება #2: MongoDB History Verification

### გასაკეთებელი:
1. შეამოწმე `main.py` → `/chat/v2` endpoint
2. დარწმუნდი რომ `conversation_store.load_history()` და `save_history()` მუშაობს
3. შეამოწმე MongoDB-ში რეალურად ინახება თუ არა history

### ვერიფიკაცია:
```bash
# გაშვებული სერვერით, გააკეთე რამდენიმე message
# შემდეგ შეამოწმე MongoDB-ში:

mongosh "mongodb+srv://..." --eval "
  use scoop_db;
  db.conversations.find({user_id: 'memory_test'}).pretty()
"
```

### რა უნდა ნახო:
- `messages` array უნდა შეიცავდეს user და model მესიჯებს
- თითოეულ მესიჯს უნდა ჰქონდეს `role` და `parts`

---

## 🎯 დავალება #3: Frontend V2 Integration

### პრობლემა:
`Chat.tsx` იძახებს `/chat/stream` (V1), უნდა გადავიდეს `/chat/v2`-ზე

### გასაკეთებელი:
1. გახსენი `scoop-frontend-original/src/components/Chat.tsx`
2. იპოვე `BACKEND_URL + '/chat/stream'` ან `/chat`
3. შეცვალე `/chat/v2`-ით
4. განაახლე response handling - V2 არ იყენებს SSE streaming-ს

### V2 Response Format:
```json
{
  "response_text_geo": "პასუხი ქართულად",
  "current_state": "CHAT",
  "quick_replies": ["პროტეინი", "კრეატინი"],
  "picked_product_ids": [],
  "carousel": null,
  "success": true
}
```

### ტესტირება:
1. `cd scoop-frontend-original && npm run dev`
2. გახსენი http://localhost:3000
3. გაგზავნე შეტყობინება და დარწმუნდი რომ პასუხი მოდის

---

## ⚠️ მნიშვნელოვანი შენიშვნები

1. **არ დაუშო Git push** - ყველაფერი ლოკალურად
2. **Model:** `gemini-3-flash-preview` ყველგან
3. **Server restart:** ცვლილებების შემდეგ `lsof -ti :8080 | xargs kill -9 && python3 main.py`

---

## 📁 ფაილის მდებარეობები

```
Backend:  /Users/maqashable/Desktop/Claude/06-01-26/scoop-ai/scoop-backend-original/
Frontend: /Users/maqashable/Desktop/Claude/06-01-26/scoop-ai/scoop-frontend-original/
```

---

**Created:** 2026-01-16T19:10
