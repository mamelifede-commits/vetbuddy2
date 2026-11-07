/**
 * Change password for any user (clinic admin, lab, owner, admin).
 *
 * SAFE usage — password NEVER hardcoded nor logged.
 *
 *   node scripts/change-password.js --email admin@vetbuddy.it
 *     → prompts for the new password interactively (invisible typing)
 *
 *   node scripts/change-password.js --email admin@vetbuddy.it --password "NEW_PW"
 *     → non-interactive (useful for scripts, but remember to clear shell history)
 *
 * Reads MONGO_URL from /app/.env (never pass credentials on CLI).
 */

const fs = require('fs');
const path = require('path');
const readline = require('readline');
const { MongoClient } = require('mongodb');
const bcrypt = require('bcryptjs');

// ---------- Load .env ----------
const envPath = path.resolve(__dirname, '..', '.env');
if (fs.existsSync(envPath)) {
  fs.readFileSync(envPath, 'utf8').split(/\r?\n/).forEach((line) => {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/i);
    if (m && !process.env[m[1]]) {
      let v = m[2];
      if (v.startsWith('"') && v.endsWith('"')) v = v.slice(1, -1);
      if (v.startsWith("'") && v.endsWith("'")) v = v.slice(1, -1);
      process.env[m[1]] = v;
    }
  });
}

const MONGO_URL = process.env.MONGO_URL;
if (!MONGO_URL) {
  console.error('❌ MONGO_URL mancante in .env');
  process.exit(1);
}

// ---------- CLI ----------
const args = process.argv.slice(2);
let email = null;
let password = null;
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--email' && args[i + 1]) { email = args[++i]; continue; }
  if (args[i] === '--password' && args[i + 1]) { password = args[++i]; continue; }
}

if (!email) {
  console.error('❌ Specifica --email <email>');
  console.error('   Esempio: node scripts/change-password.js --email admin@vetbuddy.it');
  process.exit(1);
}

function promptPassword(prompt) {
  return new Promise((resolve) => {
    const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
    // Hide input
    const stdin = process.stdin;
    process.stdout.write(prompt);
    let value = '';
    stdin.setRawMode && stdin.setRawMode(true);
    stdin.resume();
    stdin.setEncoding('utf8');
    const onData = (char) => {
      char = String(char);
      switch (char) {
        case '\n': case '\r': case '\u0004':
          stdin.setRawMode && stdin.setRawMode(false);
          stdin.pause();
          stdin.removeListener('data', onData);
          process.stdout.write('\n');
          rl.close();
          resolve(value);
          break;
        case '\u0003':
          process.exit(130);
          break;
        case '\u007f': // backspace
          if (value.length > 0) { value = value.slice(0, -1); process.stdout.write('\b \b'); }
          break;
        default:
          value += char;
          process.stdout.write('*');
      }
    };
    stdin.on('data', onData);
  });
}

(async () => {
  if (!password) {
    password = await promptPassword(`Nuova password per ${email}: `);
    const confirm = await promptPassword('Conferma password:            ');
    if (password !== confirm) {
      console.error('❌ Le password non coincidono');
      process.exit(1);
    }
  }

  if (!password || password.length < 8) {
    console.error('❌ Password troppo corta (minimo 8 caratteri)');
    process.exit(1);
  }

  const client = new MongoClient(MONGO_URL, { serverSelectionTimeoutMS: 15000 });
  try {
    await client.connect();
    const db = client.db();
    const users = db.collection('users');

    const user = await users.findOne({ email });
    if (!user) {
      console.error(`❌ Utente non trovato: ${email}`);
      process.exit(1);
    }

    const hashed = bcrypt.hashSync(password, 10);
    await users.updateOne(
      { email },
      { $set: { password: hashed, passwordChangedAt: new Date() } }
    );

    console.log(`✅ Password aggiornata per ${email} (ruolo: ${user.role})`);
    console.log('   💡 Suggerimento: cambia anche JWT_SECRET su Vercel per invalidare tutte le sessioni attive.');
  } catch (err) {
    console.error('❌ Errore:', err.message);
    process.exit(1);
  } finally {
    await client.close();
  }
})();
