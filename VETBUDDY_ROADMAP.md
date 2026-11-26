# VetBuddy — Roadmap Prodotto

> Documento operativo. Aggiornato dopo ogni rilascio. Non riscrivere il brief:
> leggi qui lo stato e il prossimo passo.

**Visione:** VetBuddy come web app veterinaria italiana per **proprietari (gratis)**,
**cliniche (29/49/79 €/mese)** e **laboratori partner**. Mobile‑first lato proprietari,
mobile + desktop lato clinica. Lingua, formati e orari italiani.

**Tre scommesse di prodotto da validare nel pilot** (non da promettere nel marketing):
1. Chiudere davvero il percorso **esame → referto → controllo**.
2. Coordinare la cura di **più animali tra più persone**.
3. Permettere la **collaborazione tra strutture** senza condividere tutta la cartella.

---

## Convenzioni di stato

| Simbolo | Significato |
|---|---|
| 🟢 Testato | Funziona, test automatici o manuali superati |
| 🟡 Parziale | Presente ma incompleto o solo UI |
| 🟣 Simulato | Finto per il pilot (laboratorio dichiarato, email disabilitate, ecc.) |
| 🔴 Assente | Non ancora implementato |
| ⚪ Non verificabile | Richiede partner esterno / dati reali |

**Regole invarianti:** nessun deploy senza conferma; nessun test su dati reali;
nessuna modifica distruttiva al DB; nessun cambio di listino/ruoli/piani attivi.

---

## Rilascio 0 — Chiusura registrazioni pubbliche + Pilot Gate ✅ COMPLETATO (in attesa pubblicazione)

**Obiettivo:** su `vetbuddy.it` nessuno può più creare un account dall'esterno;
solo gli utenti con `pilotAuthorized === true` possono accedere.
Chi viene revocato esce al prossimo API call, anche con sessione già aperta.

### 🚨 Problema di sicurezza trovato (serve la pubblicazione per chiuderlo)

Verificando la versione distribuita su `www.vetbuddy.it`, la vecchia scorciatoia
di login è **ancora attiva** sul server live: `POST /api/auth/login` con le
credenziali hardcoded restituisce HTTP 200 + token admin per `info@vetbuddy.it`.
Pubblicare Rilascio 0 chiude la vulnerabilità e revoca contemporaneamente
l'accesso di quell'account (nessuno con `pilotAuthorized !== true` passa).

### Esito test automatici backend (deep testing agent)

**FASE 1 (chiusura registrazioni)** — 8/8 PASSED (delta DB 0)
**FASE 2 (pilotAuthorized gate)** — 25/26 PASSED (unico fallimento: `GET /api/data/pets` 404 → path inesistente, non legato al gate)

Testato con utenti fittizi `__pilot_qa__*` cancellati al termine:
1. 🟢 `POST /api/auth/register` (owner & clinic) → 403 `pilotClosed`
2. 🟢 `POST /api/labs/register` → 403 anche con `invitationToken`
3. 🟢 Backdoor hardcoded rimossa + commento cancellato
4. 🟢 Login con `pilotAuthorized:true` → 200 con token e ruolo corretto
5. 🟢 Login con `pilotAuthorized:false` → 403 `pilotRevoked`, nessun token
6. 🟢 Login con campo `pilotAuthorized` assente (undefined) → 403 `pilotRevoked`
7. 🟢 Password sbagliata → 401 generico (nessuna leak che l'account esiste)
8. 🟢 Revoca mid-session blocca GET/POST/PUT/DELETE con 401 `pilotRevoked`
9. 🟢 Riautorizzazione: lo stesso token torna a funzionare
10. 🟢 Endpoint admin `GET/POST /api/admin/pilot-access` funziona
11. 🟢 Admin non può revocare se stesso (autoprotezione)
12. 🟢 Non-admin bloccato sull'endpoint admin (403)
13. 🟢 Path pubblici (health, login, forgot-password) restano accessibili senza token
14. 🟢 Conteggio utenti pre/post invariato (30 → 30)

### Dove enforcement attivo (server-side)
- `POST /api/auth/login`: verifica password + `pilotAuthorized === true`, altrimenti 403
- `GET /api/auth/me`: utente esistente + `pilotAuthorized === true`, altrimenti 401
- **Guardia dispatcher** in `/app/app/api/[[...path]]/route.js`: su GET/POST/PUT/DELETE, se c'è Bearer token e `pilotAuthorized !== true` → 401 `pilotRevoked` prima di qualsiasi handler
- Safelist `PILOT_GUARD_BYPASS_PATHS`: solo rotte strettamente pubbliche (health, login, register-403, forgot-password, reset-password, verify-email, lab profile pubblico, previsit/consent token-based)

### UI Admin (nuova tab "Accesso Pilot")
- Pagina `/admin` → 5° tab "Accesso Pilot"
- Lista utenti con: email, nome/struttura, ruolo, stato autorizzato, azione
- Toggle una-a-una Autorizza/Revoca
- Statistiche (totale / autorizzati / non autorizzati)
- Non espone password/token/reset-token
- Admin non può auto-revocarsi

### Pubblicazione — procedura in 4 passi (attesa conferma)
1. L'utente conferma in chat **la sua email admin** (solo quella, non tutta la lista)
2. Io eseguo una UPDATE mirata in produzione: `pilotAuthorized: true` SOLO su quell'account (uno solo, uso `updateOne({email: ...}, ...)`)
3. L'utente clicca **Save to GitHub** in Emergent → Vercel ridistribuisce
4. L'utente apre `vetbuddy.it` in incognito → login → tab **Accesso Pilot** → abilita i tester uno per uno

### Cosa succede automaticamente al momento del deploy
- La vecchia scorciatoia smette di funzionare (codice rimosso)
- `info@vetbuddy.it` resta in DB **ma non ha `pilotAuthorized:true`** → non può più fare login
- Qualsiasi sessione aperta con quel JWT viene respinta al primo API call successivo
- Nessun utente di produzione (tranne quello esplicitamente abilitato al passo 2) può loggarsi finché l'admin non lo autorizza dalla UI

---

## Rilascio 0.1 — Admin console minima per invitare al pilot

**Obiettivo:** poter aggiungere un nuovo invitato (clinica, proprietario o laboratorio)
**senza** riaprire le registrazioni pubbliche.

- 🔴 Pagina `/admin` → sezione "Invita al pilot" con form (email, ruolo, nome)
- 🔴 Endpoint `POST /api/admin/invite` → crea utente con `needsPasswordReset: true` e invia email di benvenuto con link di reset
- 🔴 Campo opzionale `pilotAuthorized: true` sui nuovi inviti (gli esistenti restano implicitamente autorizzati)
- 🔴 Log revocabile delle invitazioni

**Dipendenze:** nessuna. Pre-condizione per aggiungere nuove cliniche durante il pilot.

---

## Rilascio 1 — Percorso esame → referto → controllo (clinica)

**Obiettivo:** una clinica deve poter aprire VetBuddy e vedere in meno di un minuto
**quale referto, campione o famiglia aspetta ancora un'azione.**

### A. Richiesta e tracciamento del campione — 🟡 parziale

Esiste già un modulo `lab-requests` con stati inviata/accettata/campione/risultato.
Da completare:
- 🔴 Identificativo univoco visibile (slip stampabile) + eventuale QR senza dati personali
- 🔴 Stati distinti e tracciati come **eventi** (non flag): `inviata`, `accettata`, `campione_ricevuto`,
  `risultato_parziale`, `risultato_definitivo`, `verificato`
- 🔴 Nessun avanzamento stato senza azione reale

### B. Eccezioni — 🔴

- 🔴 Campione non idoneo → genera attività con responsabile e scadenza (non doppione)
- 🔴 Referto senza corrispondenza → attività "disambigua manualmente" (non auto-match su nomi identici)
- 🔴 Risultato duplicato → ignorato con marker
- 🔴 Correzione referto → crea nuova versione, archivia la precedente, riapre verifica

### C. "Da seguire oggi" — 🔴

Schermata centrale clinica: lista contestuale (animale, proprietario, cosa manca, da quanto,
responsabile, azione). Mobile + desktop.

### D. Dopo il referto — 🔴

Distingui: `verificato`, `comunicato`, `letto_dal_proprietario`, `controllo_effettuato`.
Email inviata ≠ lettura. Lettura ≠ controllo. Registrare anche contatti telefonici manuali.

### E. Modalità pilot utilizzabile subito — 🟡

- 🟡 Upload manuale PDF referto: presente; da estendere con campo "provenienza dichiarata"
- 🔴 Trend risultati confrontabili: unità, laboratorio, metodo, intervallo di riferimento

### Criterio di riuscita misurabile
"Tre domande in 1 minuto": campione da ripetere, referto in attesa di verifica,
famiglia non ancora contattata.

---

## Rilascio 2 — Esperienza famiglia multi‑animale (proprietario)

**Obiettivo:** due familiari con due animali devono capire dal telefono, senza telefonarsi,
per quale animale c'è una terapia, chi l'ha già registrata e quale appuntamento resta da confermare.

- 🟡 Home "Oggi per i miei animali" (già presente `OwnerDashboardLayout`; da ri-centrare sull'agenda operativa)
- 🔴 Terapie condivise con registrazione idempotente (server impedisce doppi "somministrata")
- 🔴 Deleghe granulari: proprietario / familiare / accompagnatore / pet sitter — per animale, azione, periodo, revocabili
- 🔴 Scheda temporanea condivisibile (QR → URL revocabile, mai dati diretti nel QR)
- 🔴 Separazione fonti dati: dichiarato dal proprietario / importato dal laboratorio / verificato dalla clinica

---

## Rilascio 3 — Prenotazioni senza conflitti

- 🟡 Prenotazione online: presente; da verificare la gestione di conflitti su **sala + attrezzatura**, non solo professionista
- 🔴 Lock atomico dell'ultimo slot (no double-booking)
- 🔴 Più animali della stessa famiglia nella stessa operazione, slot distinti per ciascuno
- 🔴 Previsita strutturata (motivo, documenti richiesti, domande clinica)
- 🔴 Protocolli di allerta clinica (interrompe autoprenotazione, non diagnosi AI)
- 🔴 Lista d'attesa con offerta automatica a paziente compatibile su slot liberati

---

## Rilascio 4 — Collaborazione tra strutture

- 🔴 Invio allo specialista con quesito clinico e documenti selezionati (non tutta la cartella)
- 🔴 Stato preso-in-carico / parere restituito
- 🔴 Importazione manuale pazienti da CSV con anteprima, disambiguazione, scarti
- 🔴 Adattatori API (solo con partner reale, mai mostrare integrazioni finte)
- 🔴 Ricerca per proprietario / animale / microchip / appuntamento / ID campione / ID richiesta — con disambiguazione obbligatoria prima di aprire

---

## Riapertura registrazioni post-pilot (requisiti obbligatori)

Quando il pilot sarà chiuso e torneremo ad aprire la registrazione pubblica, prima
di toccare la landing/UI bisogna avere pronti questi requisiti di sicurezza:

- 🔴 **Verifica email obbligatoria** al momento della registrazione: l'account resta
  "non verificato" e NON può loggarsi finché l'utente non clicca il link ricevuto per email.
  Token con scadenza (24h), possibilità di reinvio con cooldown, blocco anti-abuso.
- 🔴 Verifica email obbligatoria anche per la registrazione del laboratorio (admin del lab).
- 🔴 Protezione contro registrazioni automatiche: rate limit per IP, honeypot, eventuale
  captcha solo se spam reale rilevato.
- 🔴 Mantenere il flag `pilotAuthorized` ma spostarlo da "gate del pilot" a "accesso anticipato":
  nuovi utenti verificati entrano in lista d'attesa, admin approva.
- 🔴 Tutte le CTA di registrazione riattivate solo DOPO che backend email-verification è in produzione e testato end-to-end.
- 🔴 Testing agent: aggiungere scenario di registrazione + verifica email + login prima e dopo verifica.

---

## Prezzi e pilot (non pubblicare senza conferma)

Modello proposto, da confrontare con i piani attuali già acquistati:
- Proprietari: gratis
- Cliniche: 29 € agenda+comunicazioni / 49 € + "Da seguire oggi" + richiami / 79 € + diagnostica avanzata
- Laboratori: 6 mesi partner gratuiti o 50 richieste, poi piano a volume
- Prezzo per struttura (non per utente) per non penalizzare la segreteria

Pilot: 30 e 60 giorni, due percorsi:
1. Clinica VetBuddy + proprio gestionale (import CSV)
2. Clinica + laboratorio partner

Metriche: tempo amministrativo per pratica, richieste senza esito, tempo arrivo→verifica,
famiglie ancora da contattare, controlli completati, slot recuperati.

---

## Regole di consegna (ogni rilascio)

- Autorizzazioni **lato server** (mai solo UI)
- Isolamento multi-tenant tra cliniche
- Idempotenza su ritentativi (no doppi invii/azioni)
- Demo con dati sintetici (1 famiglia, 2 animali, 2 persone con permessi diversi, 1 clinica, 1 laboratorio simulato dichiarato)
- Mostrare anche il caso che va storto e come si risolve
- Ogni rilascio: cosa c'era prima / cosa è stato aggiunto / come provarlo in 3 passi / esito test / cosa resta simulato / cosa serve da un partner
- Prima di pubblicare: **una** conferma specifica
- Mai dire "online" se hai verificato solo l'anteprima
