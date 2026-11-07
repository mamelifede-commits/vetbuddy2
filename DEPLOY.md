# 🚀 VetBuddy — Guida al Deploy e alla Ripresa del Progetto

> Questo file ti serve quando riprenderai VetBuddy dopo la pausa dell'abbonamento Emergent.
> **Non contiene credenziali**: tutti i valori sensibili sono riferiti a variabili ambiente che dovrai impostare manualmente nei pannelli di Vercel / MongoDB Atlas / ecc.

---

## 📋 Indice
1. [Panoramica dell'architettura](#1-panoramica-dellarchitettura)
2. [Variabili ambiente richieste](#2-variabili-ambiente-richieste)
3. [Ripartire da Emergent (consigliato)](#3-ripartire-da-emergent-consigliato)
4. [Deploy su Vercel (alternativa)](#4-deploy-su-vercel-alternativa)
5. [Ripristino database da backup](#5-ripristino-database-da-backup)
6. [Rotazione password MongoDB Atlas](#6-rotazione-password-mongodb-atlas)
7. [Riattivazione delle funzioni AI](#7-riattivazione-delle-funzioni-ai)
8. [Checklist post-ripresa](#8-checklist-post-ripresa)

---

## 1. Panoramica dell'architettura

- **Frontend + API**: Next.js 14 App Router (una sola app, server + client)
- **Database**: MongoDB Atlas (cluster condiviso o dedicato)
- **Integrazioni terze**:
  - Stripe (pagamenti)
  - Resend (email transazionali)
  - Twilio (WhatsApp)
  - Google Maps + Geocoding (directory cliniche)
  - Google OAuth (login clienti)
  - OpenAI / Emergent LLM (anamnesi AI, chat, briefing)
- **Processi schedulati**: definiti in `.emergent/crons.yml` (job giornalieri e orari)
- **Backup DB**: script `scripts/export-db.js` → archivio `.tar.gz` in `/app/backup/`

Codice principale:
- Route API → `app/api/[[...path]]/modules/*`
- Pagine → `app/*/page.js`
- Script operativi → `scripts/*`

---

## 2. Variabili ambiente richieste

Tutte queste variabili vanno impostate nel pannello della piattaforma di hosting (Emergent / Vercel). **Mai committarle nel repo.**

### Database
| Variabile | Descrizione |
|-----------|-------------|
| `MONGO_URL` | Stringa di connessione MongoDB Atlas (`mongodb+srv://...`) |
| `DB_NAME` | Nome del database (default: `vetbuddy`) |

### App
| Variabile | Descrizione |
|-----------|-------------|
| `NEXT_PUBLIC_BASE_URL` | URL pubblico dell'app (es. `https://app.vetbuddy.it`) |
| `CORS_ORIGINS` | Lista origini consentite, separate da virgola |
| `JWT_SECRET` | Stringa casuale per firmare i token di sessione (ruotala se qualcuno ha visto il valore) |

### AI
| Variabile | Descrizione |
|-----------|-------------|
| `AI_FEATURES_ENABLED` | `true` per abilitare AI, `false` per disattivarla temporaneamente |
| `EMERGENT_LLM_KEY` | Chiave gestita da Emergent (valida solo con abbonamento attivo) |
| `OPENAI_API_KEY` | Fallback indipendente da Emergent — ottienila su https://platform.openai.com/api-keys |

### Pagamenti (Stripe)
| Variabile | Descrizione |
|-----------|-------------|
| `STRIPE_SECRET_KEY` | Secret key (sk_live_... o sk_test_...) |
| `NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY` | Publishable key (pk_...) |
| `STRIPE_API_KEY` | Alias usato da alcune route (stesso valore di `STRIPE_SECRET_KEY`) |
| `STRIPE_WEBHOOK_SECRET` | Secret del webhook configurato in Stripe → Developers → Webhooks |

### Email (Resend)
| Variabile | Descrizione |
|-----------|-------------|
| `RESEND_API_KEY` | API key da https://resend.com/api-keys |
| `EMAIL_FROM` | Mittente verificato (es. `noreply@vetbuddy.it`) |

### WhatsApp (Twilio)
| Variabile | Descrizione |
|-----------|-------------|
| `TWILIO_ACCOUNT_SID` | Account SID da console.twilio.com |
| `TWILIO_AUTH_TOKEN` | Auth token |
| `TWILIO_WHATSAPP_NUMBER` | Numero sandbox o approvato (formato `whatsapp:+14155238886`) |

### Google
| Variabile | Descrizione |
|-----------|-------------|
| `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY` | Maps JavaScript + Places API |
| `GOOGLE_GEOCODING_API_KEY` | Geocoding API |
| `GOOGLE_CLIENT_ID` | OAuth 2.0 Client ID |
| `GOOGLE_CLIENT_SECRET` | OAuth 2.0 Client Secret |

### Ricetta Elettronica Veterinaria (opzionale)
| Variabile | Descrizione |
|-----------|-------------|
| `REV_FEATURE_ENABLED` | `true`/`false` |
| `REV_MANUAL_MODE` | `true` se la firma avviene offline |
| `REV_ENVIRONMENT` | `sandbox` o `production` |

### Landing / Coming soon
| Variabile | Descrizione |
|-----------|-------------|
| `NEXT_PUBLIC_COMING_SOON` | `true` per mostrare landing page al posto dell'app |

---

## 3. Ripartire da Emergent (consigliato)

1. Riattiva l'abbonamento Emergent dalla pagina **Billing**.
2. Apri il progetto VetBuddy: l'ambiente di preview si riavvia automaticamente.
3. Verifica che `MONGO_URL` punti ancora al cluster Atlas giusto:
   ```bash
   grep MONGO_URL /app/.env
   ```
4. Riattiva l'AI (vedi [sezione 7](#7-riattivazione-delle-funzioni-ai)).
5. Testa un login clinica e un login admin (le credenziali admin sono in `/app/.secure/admin-credentials.txt`).
6. Esegui subito un nuovo backup:
   ```bash
   cd /app && node scripts/export-db.js
   ```

---

## 4. Deploy su Vercel (alternativa)

Solo se vuoi staccarti completamente da Emergent.

### Passo 1 — Repository
Il codice è già su GitHub (dopo il "Save to GitHub"). Non serve altro.

### Passo 2 — Crea progetto Vercel
1. Vai su https://vercel.com/new
2. Importa il repository `vetbuddy`
3. Framework preset: **Next.js** (autorilevato)
4. Root directory: `/` (il repo ha Next.js alla radice)

### Passo 3 — Variabili ambiente
Nel pannello Vercel → Settings → Environment Variables, incolla tutte le variabili elencate in [sezione 2](#2-variabili-ambiente-richieste), **tranne** `EMERGENT_LLM_KEY` (non funziona fuori da Emergent) e assicurati di impostare `OPENAI_API_KEY`.

### Passo 4 — Dominio custom
Vercel → Settings → Domains → aggiungi `app.vetbuddy.it` (o simile) e configura i record DNS come indicato.

### Passo 5 — Webhook Stripe
In Stripe Dashboard → Developers → Webhooks aggiungi l'endpoint:
```
https://<dominio>/api/stripe/webhook
```
Copia il nuovo `whsec_...` in `STRIPE_WEBHOOK_SECRET` su Vercel.

### Passo 6 — Cron jobs
Vercel non legge `.emergent/crons.yml`. Usa **Vercel Cron Jobs** (`vercel.json`):
```json
{
  "crons": [
    { "path": "/api/cron/daily",  "schedule": "0 7 * * *" },
    { "path": "/api/cron/hourly", "schedule": "0 * * * *" }
  ]
}
```

---

## 5. Ripristino database da backup

Il backup più recente è in `/app/backup/vetbuddy-db-backup-*.tar.gz` (non committato su GitHub — scaricalo dalla preview prima di sospendere).

### Opzione A — Ripristino rapido (stesso cluster Atlas)
```bash
cd /app
tar -xzf backup/vetbuddy-db-backup-YYYYMMDD.tar.gz -C /tmp/
node scripts/import-db.js --dir /tmp/db-exports --db vetbuddy
```

### Opzione B — Ripristino su cluster nuovo
1. Crea il cluster su MongoDB Atlas.
2. Crea un utente DB con ruolo `readWrite`.
3. Whitelist IP `0.0.0.0/0` (o gli IP di Vercel).
4. Aggiorna `MONGO_URL` nel pannello ambiente.
5. Esegui lo stesso comando della opzione A.

---

## 6. Rotazione password MongoDB Atlas

Da fare periodicamente, **soprattutto** se la vecchia password è apparsa in qualsiasi file committato.

1. https://cloud.mongodb.com → Database Access
2. Modifica l'utente → **Edit Password** → `Autogenerate Secure Password`
3. Copia la nuova password
4. Costruisci la stringa aggiornata:
   ```
   mongodb+srv://<user>:<NUOVA_PASSWORD_URL_ENCODED>@<cluster>/?retryWrites=true&w=majority
   ```
   > Se la password contiene `@`, `/`, `:`, `#`, `%` → fai URL-encode (es. `@` → `%40`).
5. Incolla la nuova stringa come `MONGO_URL` nel pannello ambiente di Emergent o Vercel.
6. Fai redeploy / restart dei servizi.
7. Verifica con un login nell'app.

**Non committare mai `MONGO_URL` nel repo.** È già nel `.gitignore` tramite `.env`.

---

## 7. Riattivazione delle funzioni AI

Le funzioni AI (chat `/api/chat`, anamnesi `/api/ai`) sono state disattivate via feature flag per non consumare quote durante la pausa.

### Per riattivare:
Nel pannello variabili ambiente (Emergent / Vercel):
```
AI_FEATURES_ENABLED=true
```
E assicurati di avere almeno una tra:
- `EMERGENT_LLM_KEY` (se stai su Emergent con abbonamento attivo)
- `OPENAI_API_KEY` (se stai su Vercel o vuoi indipendenza)

Il codice sceglie automaticamente l'Emergent proxy se la chiave inizia con `sk-emergent-`, altrimenti fa fallback su OpenAI diretto.

### Per disattivare di nuovo:
```
AI_FEATURES_ENABLED=false
```
Gli endpoint rispondono `503` con messaggio informativo e **non chiamano l'LLM**.

---

## 8. Checklist post-ripresa

Al rientro dalla pausa:
- [ ] `MONGO_URL` corretto e cluster Atlas raggiungibile
- [ ] Nuovo backup fatto (`node scripts/export-db.js`) e archiviato localmente
- [ ] `AI_FEATURES_ENABLED=true` se vuoi riattivare chat/anamnesi
- [ ] Chiavi API ancora valide: Stripe, Resend, Twilio, Google Maps, OpenAI
- [ ] Webhook Stripe punta all'URL giusto
- [ ] Password admin ancora nota (`cat /app/.secure/admin-credentials.txt`)
- [ ] Login clinica demo funziona
- [ ] Un ciclo prenotazione → pagamento di test completato
- [ ] Un invio WhatsApp di test (sandbox Twilio)
- [ ] Cron job giornaliero visibile nei log

---

## 📎 Riferimenti rapidi

| Cosa | Dove |
|------|------|
| Credenziali admin (locale, gitignored) | `/app/.secure/admin-credentials.txt` |
| Cambio password utenti | `node scripts/change-password.js --email <email>` |
| Export DB | `node scripts/export-db.js` |
| Import DB | `node scripts/import-db.js --dir <path> --db vetbuddy` |
| Log Next.js | `tail -f /var/log/supervisor/nextjs.out.log` |
| Restart servizi | `sudo supervisorctl restart all` |

---

_Ultimo aggiornamento: Giugno 2025 — Prima del "Save to GitHub" e pausa abbonamento._
