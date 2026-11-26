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

## Rilascio 0 — Chiusura registrazioni pubbliche ✅ COMPLETATO

**Obiettivo:** su `vetbuddy.it` nessuno può più creare un account dall'esterno;
chi esiste nel DB continua a fare login con il proprio ruolo.

### Esito test automatici backend (deep testing agent, 2026-11-26)
**8/8 PASSED. Delta DB utenti: 0 (30 → 30). Nessun side effect.**

1. 🟢 `POST /api/auth/register` (owner) → 403 `pilotClosed`, utente non creato
2. 🟢 `POST /api/auth/register` (clinic) → 403 `pilotClosed`, utente non creato
3. 🟢 `POST /api/labs/register` → 403 `pilotClosed` anche con `invitationToken`, lab non creato
4. 🟢 Backdoor `info@vetbuddy.it / vetbuddy2025!` → 401 "Credenziali non valide", nessun account creato/resettato
5. 🟢 Login admin/clinic/owner esistenti → 200 con token corretto
6. 🟢 JWT valido su utente inesistente → 401 "Account non trovato o non più autorizzato"
7. 🟢 `POST /api/auth/forgot-password` su email inesistente → 200 generico, utente non creato
8. 🟢 Conteggio utenti pre/post test: 30 → 30 (delta 0)

### Esito visivo frontend (screenshot verificati)
- 🟢 Mobile iPhone (390×844) e desktop (1920×800): landing non autenticata mostra logo + badge "Pilot chiuso" + "Accesso Team" + testo pilot + pulsante "Accedi". Titolo non tagliato.
- 🟢 `/login` mostra SOLO il tab Accedi, niente "Registrati" visibile
- 🟢 Vecchio link `/login?mode=register&role=clinic` → URL normalizzato, mostra solo email + password + "Password dimenticata"
- 🟢 Nessun campo di iscrizione (ruolo, Nome Clinica, P.IVA, Nome laboratorio...) raggiungibile dall'UI

### Stato finale (aggiornato al termine di questo rilascio)

| Elemento | Stato | Note |
|---|---|---|
| Landing `/` non autenticata → "Accesso Team" (logo, titolo, testo pilot, "Accedi") | 🟢 | `TeamAccessLanding.js`, mobile‑first iPhone |
| `AuthForm`: tab "Registrati" rimossa, form di iscrizione nascosto | 🟢 | Solo il tab "Accedi" resta |
| Parametro URL legacy `?mode=register` → ignorato, mostra login | 🟢 | `login/page.js` normalizza |
| `POST /api/auth/register` → 403 + messaggio pilot | 🟢 | `auth.js` server-side block |
| `POST /api/labs/register` → 403 + messaggio pilot | 🟢 | `lab-profile.js` server-side block |
| Backdoor admin hardcoded (`info@vetbuddy.it / vetbuddy2025!`) rimossa | 🟢 | `auth.js` — l'utente admin esistente non viene toccato |
| CTA "Registrati" su `FullLandingPage`, `/presentazione`, `/directory`, `/laboratorio/[slug]`, `/connect/accept/[token]` → "Accedi" o rimosse | 🟢 | 12+ pulsanti aggiornati |
| Password dimenticata e verifica email **NON** creano account | 🟢 | Verificato: solo update di utenti esistenti |
| `auth/me` con token di utente eliminato → 401 | 🟢 | Fix sicurezza aggiuntivo |

### Pubblicazione
- **In attesa di conferma utente** per pubblicazione
- Comando esatto per l'utente: `Save to GitHub` nell'input chat di Emergent → Vercel ri-deploya in automatico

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
