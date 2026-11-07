# VetBuddy — Database Export

**Esportato il:** 2025-11-07
**Database:** `vetbuddy`
**Raccolte:** 53
**Documenti totali:** 725
**Dimensione totale:** ~14 MB

> 📸 **Che cos'è questo:** uno snapshot completo del database MongoDB di produzione di VetBuddy, pensato come backup versionato e riprovabile su qualsiasi istanza MongoDB.

---

## ⚠️ AVVISO PRIVACY — Leggere prima di pubblicare

Questo dump contiene **dati personali reali** (utenti, email, password hashate bcrypt, dati clinici dei pet, transazioni Stripe, documenti sanitari). Trattalo come materiale sensibile.

### ✅ Repo GitHub **privato**
Nessuna azione aggiuntiva richiesta — i dati restano accessibili solo a te e ai collaboratori che inviti.

### 🚫 Repo GitHub **pubblico**
**NON pubblicare questa cartella così com'è.** Prima rimuovi o anonimizza:

| File | Contiene | Azione consigliata |
|---|---|---|
| `users.json` | Email + password hashate bcrypt dei clienti | **Escludere** o sostituire le password con hash dummy |
| `owners.json` | Dati proprietari pet | **Escludere** o anonimizzare nomi/email/telefono |
| `pet_passports.json` | Dati sanitari pet | **Escludere** |
| `pets.json` | Nomi/chip pet + proprietari | Anonimizzare |
| `payment_transactions.json` | Pagamenti Stripe + importi | **Escludere** |
| `invoices.json` | Fatture con dati fiscali | **Escludere** |
| `documents.json` | Documenti clinici (base64) | **Escludere** |
| `lab_reports.json` | Referti PDF (base64) | **Escludere** |
| `prescriptions.json` | Prescrizioni mediche | **Escludere** |
| `lab_requests.json` | Richieste di analisi | **Escludere** |
| `messages.json` | Conversazioni owner↔clinica | **Escludere** |
| `whatsapp_logs.json` | Log messaggi WhatsApp | **Escludere** |

**Modo veloce** — crea `/app/db-exports/.gitignore` con:

```gitignore
users.json
owners.json
pet_passports.json
pets.json
payment_transactions.json
invoices.json
documents.json
lab_reports.json
prescriptions.json
prescription_items.json
prescription_audit_events.json
lab_requests.json
lab_reports.json
messages.json
whatsapp_logs.json
webhook_logs.json
```

---

## 📁 Contenuto

- **53 file JSON** — uno per raccolta MongoDB
- **`_manifest.json`** — inventario con nome, numero documenti e dimensione KB per ciascuna raccolta
- **`README.md`** — questo file

Raccolte principali:

| File | Documenti | Descrizione |
|---|---|---|
| `users.json` | 30 | Utenti (clinica, lab, owner, admin) |
| `pets.json` | 30 | Pet |
| `appointments.json` | 31 | Appuntamenti |
| `payment_transactions.json` | 28 | Transazioni Stripe |
| `invoices.json` | 6 | Fatture |
| `lab_reports.json` | 5 (13 MB) | Referti di laboratorio con PDF embeddati |
| `automation_logs.json` | 226 | Log automazioni |
| `clinic_analytics_events.json` | 32 | Eventi analytics clinica |

Elenco completo in `_manifest.json`.

---

## 🧩 Formato

Ogni file è un **array JSON di documenti**. I tipi BSON di MongoDB sono serializzati in **Extended JSON v2**, quindi il re-import è **lossless**:

| Tipo BSON | JSON serializzato |
|---|---|
| `ObjectId` | `{ "$oid": "507f1f77bcf86cd799439011" }` |
| `Date` | `{ "$date": "2025-01-15T10:30:00.000Z" }` |
| `Binary` | `{ "$binary": "base64...", "$subType": 0 }` |
| `Long` | `{ "$numberLong": "9223372036854775807" }` |
| `Decimal128` | `{ "$numberDecimal": "19.99" }` |

---

## 🔄 Re-import

### Opzione 1 — Script del progetto (consigliato)

Ripristina l'intero database su un'istanza vuota:

```bash
cd /app && node scripts/import-db.js --drop
```

Ripristina solo alcune raccolte:

```bash
node scripts/import-db.js --only users,pets,appointments --drop
```

Prova senza scrivere:

```bash
node scripts/import-db.js --dry-run
```

Da una cartella custom:

```bash
node scripts/import-db.js --dir ./backup-2025-11 --drop
```

Lo script legge `MONGO_URL` e `DB_NAME` dal `.env` del progetto e riconverte automaticamente i tag Extended JSON in tipi BSON.

### Opzione 2 — `mongoimport` nativo

```bash
mongoimport --uri "<MONGO_URL>" --db vetbuddy \
  --collection users --file db-exports/users.json --jsonArray
```

Ripeti per ciascuna collezione (o scripta un loop). Richiede `mongodb-database-tools` installato.

---

## 🔁 Rigenerare questo dump

```bash
cd /app && node scripts/export-db.js
```

Output di default: `/app/db-exports/`. Opzioni disponibili:

```bash
node scripts/export-db.js --out ./backup-$(date +%F) --no-pretty
```
