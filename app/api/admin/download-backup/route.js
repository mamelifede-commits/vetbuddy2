import { NextResponse } from 'next/server';
import { getUserFromRequest } from '@/lib/auth';
import fs from 'fs';
import path from 'path';

export const dynamic = 'force-dynamic';

const ADMIN_EMAIL = 'admin@vetbuddy.it';
const BACKUP_DIR = '/app/backup';
// Default file served when no ?file= is specified AND ?list is not set
const DEFAULT_FILE = 'vetbuddy-clean-20261107-1612.tar.gz';

function isAdmin(user) {
  if (!user) return false;
  return user.email === ADMIN_EMAIL || user.role === 'admin';
}

// List backup files safely (whitelist by extension)
function listBackupFiles() {
  try {
    if (!fs.existsSync(BACKUP_DIR)) return [];
    return fs
      .readdirSync(BACKUP_DIR)
      .filter((name) => !name.startsWith('.') && (name.endsWith('.tar.gz') || name.endsWith('.zip')))
      .map((name) => {
        const full = path.join(BACKUP_DIR, name);
        try {
          const stat = fs.statSync(full);
          if (!stat.isFile()) return null;
          return {
            name,
            size: stat.size,
            sizeMB: +(stat.size / (1024 * 1024)).toFixed(2),
            modified: stat.mtime.toISOString(),
            isDefault: name === DEFAULT_FILE,
          };
        } catch (_) {
          return null;
        }
      })
      .filter(Boolean)
      .sort((a, b) => (a.isDefault ? -1 : b.isDefault ? 1 : b.modified.localeCompare(a.modified)));
  } catch (e) {
    return [];
  }
}

// Safely resolve a requested file name inside BACKUP_DIR (no path traversal)
function resolveSafePath(requestedName) {
  if (!requestedName) return null;
  // Strip any path separators – only basenames are allowed
  const base = path.basename(requestedName);
  if (base !== requestedName) return null;
  if (!/^[A-Za-z0-9._-]+\.(tar\.gz|tgz|zip)$/i.test(base)) return null;
  const full = path.resolve(BACKUP_DIR, base);
  if (!full.startsWith(BACKUP_DIR + path.sep) && full !== BACKUP_DIR) return null;
  if (!fs.existsSync(full)) return null;
  const stat = fs.statSync(full);
  if (!stat.isFile()) return null;
  return { full, base, size: stat.size };
}

// GET
//  - /api/admin/download-backup                 → JSON list (backwards-compatible with older cached UIs)
//  - /api/admin/download-backup?list=1          → JSON list (explicit)
//  - /api/admin/download-backup?file=xxx        → stream the specified file (whitelist)
//  - /api/admin/download-backup?file=default    → stream DEFAULT_FILE
export async function GET(request) {
  try {
    const user = getUserFromRequest(request);
    if (!isAdmin(user)) {
      return NextResponse.json({ error: 'Non autorizzato' }, { status: 401 });
    }

    const { searchParams } = new URL(request.url);
    const list = searchParams.get('list') || searchParams.get('action');
    const file = searchParams.get('file');

    // No file param → return JSON list (safe default – prevents JSON.parse(binary) in old UIs)
    if (!file || list === '1' || list === 'true' || list === 'list') {
      return NextResponse.json({
        files: listBackupFiles(),
        default: DEFAULT_FILE,
      });
    }

    // Resolve file to serve
    const requested = file === 'default' ? DEFAULT_FILE : file;
    const target = resolveSafePath(requested);
    if (!target) {
      return NextResponse.json(
        { error: `File non trovato: ${requested}` },
        { status: 404 }
      );
    }

    const nodeStream = fs.createReadStream(target.full);
    // Convert Node.js Readable stream to Web ReadableStream for NextResponse
    const webStream = new ReadableStream({
      start(controller) {
        nodeStream.on('data', (chunk) => {
          controller.enqueue(new Uint8Array(chunk));
        });
        nodeStream.on('end', () => {
          try { controller.close(); } catch (_) {}
        });
        nodeStream.on('error', (err) => {
          try { controller.error(err); } catch (_) {}
        });
      },
      cancel() {
        try { nodeStream.destroy(); } catch (_) {}
      },
    });

    return new NextResponse(webStream, {
      status: 200,
      headers: {
        'Content-Type': 'application/gzip',
        'Content-Disposition': `attachment; filename="${target.base}"`,
        'Content-Length': String(target.size),
        'Cache-Control': 'no-store, no-cache, must-revalidate, private',
      },
    });
  } catch (error) {
    console.error('Error serving backup download:', error);
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}

// HEAD – metadata only (returns size of default or ?file)
export async function HEAD(request) {
  try {
    const user = getUserFromRequest(request);
    if (!isAdmin(user)) {
      return new NextResponse(null, { status: 401 });
    }
    const { searchParams } = new URL(request.url);
    const file = searchParams.get('file');
    const requested = !file || file === 'default' ? DEFAULT_FILE : file;
    const target = resolveSafePath(requested);
    if (!target) return new NextResponse(null, { status: 404 });
    return new NextResponse(null, {
      status: 200,
      headers: {
        'Content-Type': 'application/gzip',
        'Content-Length': String(target.size),
      },
    });
  } catch (error) {
    return new NextResponse(null, { status: 500 });
  }
}
