# VetBuddy — Test Credentials

> Updated after admin password rotation (pre-"Save to GitHub" security hardening).
> The real admin password is stored in `/app/.secure/admin-credentials.txt` (gitignored).

## Clinica / Veterinario Demo
- **Email**: demo@vetbuddy.it
- **Password**: VetBuddy2025!Secure
- **Ruolo**: clinic admin

## Admin Sistema
- **Email**: admin@vetbuddy.it
- **Password**: *stored securely in `/app/.secure/admin-credentials.txt`*
- **Note**: rotate via `node scripts/change-password.js --email admin@vetbuddy.it`

## Laboratorio Demo
- **Email**: laboratorio1@vetbuddy.it
- **Password**: Lab2025!
- **Ruolo**: lab

## Testing notes for testing-agents
- Any automated test that needs the admin password should read it from
  `/app/.secure/admin-credentials.txt` (first-line parser) or, if missing,
  reset via `node scripts/change-password.js --email admin@vetbuddy.it --password "<testpw>"`.
- Never hardcode the admin password in commits.
