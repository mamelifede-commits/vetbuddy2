/**
 * Export every MongoDB collection in the configured database to JSON files.
 *
 * Usage:
 *   node scripts/export-db.js [--out ./db-exports] [--pretty]
 *
 * Reads MONGO_URL and DB_NAME from /app/.env
 */

const fs = require('fs');
const path = require('path');
const { MongoClient } = require('mongodb');

// Load .env manually (no dotenv dep guaranteed in this script context)
const envPath = path.resolve(__dirname, '..', '.env');
if (fs.existsSync(envPath)) {
  const envRaw = fs.readFileSync(envPath, 'utf8');
  envRaw.split(/\r?\n/).forEach((line) => {
    const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/i);
    if (m && !process.env[m[1]]) {
      let v = m[2];
      if (v.startsWith('"') && v.endsWith('"')) v = v.slice(1, -1);
      if (v.startsWith("'") && v.endsWith("'")) v = v.slice(1, -1);
      process.env[m[1]] = v;
    }
  });
}

// Parse CLI args
const args = process.argv.slice(2);
let outDir = path.resolve(__dirname, '..', 'db-exports');
let pretty = true;
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--out' && args[i + 1]) {
    outDir = path.resolve(args[i + 1]);
    i++;
  } else if (args[i] === '--pretty') {
    pretty = true;
  } else if (args[i] === '--no-pretty') {
    pretty = false;
  }
}

const MONGO_URL = process.env.MONGO_URL;
const DB_NAME = process.env.DB_NAME;

if (!MONGO_URL) {
  console.error('❌ MONGO_URL non trovato in .env');
  process.exit(1);
}
if (!DB_NAME) {
  console.error('❌ DB_NAME non trovato in .env');
  process.exit(1);
}

// Custom JSON replacer to handle BSON types gracefully
function bsonReplacer(_key, value) {
  if (value === null || value === undefined) return value;
  // ObjectId -> hex string wrapped in $oid for restorability
  if (typeof value === 'object' && value._bsontype === 'ObjectId') {
    return { $oid: value.toHexString() };
  }
  // Date -> ISO string wrapped in $date
  if (value instanceof Date) {
    return { $date: value.toISOString() };
  }
  // Binary (e.g. UUID BinData) -> base64 wrapped
  if (typeof value === 'object' && value._bsontype === 'Binary') {
    return { $binary: value.buffer.toString('base64'), $subType: value.sub_type };
  }
  // Long -> string (safe for JSON)
  if (typeof value === 'object' && value._bsontype === 'Long') {
    return { $numberLong: value.toString() };
  }
  // Decimal128 -> string
  if (typeof value === 'object' && value._bsontype === 'Decimal128') {
    return { $numberDecimal: value.toString() };
  }
  return value;
}

(async () => {
  const startedAt = new Date();
  console.log('🚀 Avvio export DB');
  console.log('   DB:', DB_NAME);
  console.log('   Output:', outDir);

  if (!fs.existsSync(outDir)) {
    fs.mkdirSync(outDir, { recursive: true });
  }

  const client = new MongoClient(MONGO_URL, {
    serverSelectionTimeoutMS: 15000,
  });

  try {
    await client.connect();
    const db = client.db(DB_NAME);

    const collections = await db.listCollections({}, { nameOnly: true }).toArray();
    // Filter out system collections
    const userCollections = collections.filter((c) => !c.name.startsWith('system.'));

    console.log(`📚 Trovate ${userCollections.length} raccolte:`);
    userCollections.forEach((c) => console.log('   •', c.name));

    const manifest = {
      exportedAt: startedAt.toISOString(),
      database: DB_NAME,
      collections: [],
    };

    for (const c of userCollections) {
      const collName = c.name;
      const safeFile = collName.replace(/[^a-zA-Z0-9_\-]/g, '_') + '.json';
      const filePath = path.join(outDir, safeFile);

      process.stdout.write(`   ⏳ Export ${collName}... `);
      const cursor = db.collection(collName).find({});
      const docs = await cursor.toArray();

      const json = pretty
        ? JSON.stringify(docs, bsonReplacer, 2)
        : JSON.stringify(docs, bsonReplacer);

      fs.writeFileSync(filePath, json, 'utf8');
      const sizeKb = (Buffer.byteLength(json, 'utf8') / 1024).toFixed(1);
      console.log(`✅ ${docs.length} documenti (${sizeKb} KB)`);

      manifest.collections.push({
        name: collName,
        file: safeFile,
        documents: docs.length,
        sizeKB: Number(sizeKb),
      });
    }

    // Write manifest
    const manifestPath = path.join(outDir, '_manifest.json');
    fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2), 'utf8');

    // Write README
    const readmePath = path.join(outDir, 'README.md');
    const totalDocs = manifest.collections.reduce((a, b) => a + b.documents, 0);
    const readme = `# VetBuddy — Database Export

**Esportato il:** ${startedAt.toISOString()}
**Database:** \`${DB_NAME}\`
**Raccolte:** ${manifest.collections.length}
**Documenti totali:** ${totalDocs}

## Contenuto

${manifest.collections
  .map(
    (c) =>
      `- \`${c.file}\` — **${c.name}** · ${c.documents} documenti · ${c.sizeKB} KB`
  )
  .join('\n')}

## Formato

Ogni file è un array JSON di documenti. I tipi BSON sono serializzati in formato Extended JSON v2:

- \`ObjectId\` → \`{ "$oid": "..." }\`
- \`Date\` → \`{ "$date": "ISO string" }\`
- \`Binary\` → \`{ "$binary": "base64", "$subType": n }\`
- \`Long\` → \`{ "$numberLong": "..." }\`
- \`Decimal128\` → \`{ "$numberDecimal": "..." }\`

## Re-import (opzionale)

Per reimportare una collezione su un DB di destinazione:

\`\`\`bash
mongoimport --uri "<MONGO_URL>" --db <DB_NAME> --collection <nome> \\
  --file db-exports/<nome>.json --jsonArray
\`\`\`
`;
    fs.writeFileSync(readmePath, readme, 'utf8');

    console.log('');
    console.log('📝 Manifest:', manifestPath);
    console.log('📘 README:  ', readmePath);
    console.log(`✅ Completato. ${manifest.collections.length} raccolte · ${totalDocs} documenti totali.`);
  } catch (err) {
    console.error('❌ Errore durante l\'export:', err.message);
    process.exit(1);
  } finally {
    await client.close();
  }
})();
