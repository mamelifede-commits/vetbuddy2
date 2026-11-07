import { NextResponse } from 'next/server';
import { getUserFromRequest } from '@/lib/auth';
import fs from 'fs';
import path from 'path';

export const dynamic = 'force-dynamic';

const ADMIN_EMAIL = 'info@vetbuddy.it';
const BACKUP_DIR = path.resolve(process.cwd(), 'backup');

function isAdmin(user) {
  if (!user) return false;
  // Accept either the canonical admin email OR any user with role === 'admin'
  return user.email === ADMIN_EMAIL || user.role === 'admin';
}

/**
 * GET /api/admin/download-backup
 *   → lists available backup archives (admin only)
 *
 * GET /api/admin/download-backup?file=vetbuddy-db-backup-YYYYMMDD-HHMMSSZ.tar.gz
 *   → streams the archive as download (admin only)
 */
export async function GET(request) {
  // Auth: admin only
  const user = getUserFromRequest(request);
  if (!isAdmin(user)) {
    return NextResponse.json({ error: 'Non autorizzato' }, { status: 401 });
  }

  if (!fs.existsSync(BACKUP_DIR)) {
    return NextResponse.json(
      { error: 'Nessun backup disponibile', backups: [] },
      { status: 404 }
    );
  }

  const url = new URL(request.url);
  const requestedFile = url.searchParams.get('file');

  // --- LIST MODE ---
  if (!requestedFile) {
    const files = fs
      .readdirSync(BACKUP_DIR)
      .filter((f) => /^vetbuddy-db-backup-.*\.tar\.gz$/.test(f))
      .map((f) => {
        const full = path.join(BACKUP_DIR, f);
        const stat = fs.statSync(full);
        return {
          file: f,
          sizeBytes: stat.size,
          sizeMB: +(stat.size / 1024 / 1024).toFixed(2),
          createdAt: stat.mtime.toISOString(),
          downloadUrl: `/api/admin/download-backup?file=${encodeURIComponent(f)}`,
        };
      })
      .sort((a, b) => b.createdAt.localeCompare(a.createdAt));

    return NextResponse.json({ backups: files });
  }

  // --- DOWNLOAD MODE ---
  // Harden against path traversal: only allow plain filenames we generated
  if (!/^vetbuddy-db-backup-[0-9A-Za-z\-_]+\.tar\.gz$/.test(requestedFile)) {
    return NextResponse.json({ error: 'Nome file non valido' }, { status: 400 });
  }

  const filePath = path.join(BACKUP_DIR, requestedFile);
  // Final path must stay inside BACKUP_DIR
  if (!filePath.startsWith(BACKUP_DIR + path.sep) || !fs.existsSync(filePath)) {
    return NextResponse.json({ error: 'File non trovato' }, { status: 404 });
  }

  const stat = fs.statSync(filePath);
  const buffer = fs.readFileSync(filePath);

  return new NextResponse(buffer, {
    status: 200,
    headers: {
      'Content-Type': 'application/gzip',
      'Content-Length': String(stat.size),
      'Content-Disposition': `attachment; filename="${requestedFile}"`,
      'Cache-Control': 'no-store, no-cache, must-revalidate',
    },
  });
}
