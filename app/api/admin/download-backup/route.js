import { NextResponse } from 'next/server';
import { getUserFromRequest } from '@/lib/auth';
import fs from 'fs';
import path from 'path';

export const dynamic = 'force-dynamic';

const ADMIN_EMAIL = 'admin@vetbuddy.it';
const BACKUP_FILE = '/app/backup/vetbuddy-clean-20261107-1612.tar.gz';
const DOWNLOAD_NAME = 'vetbuddy-clean-20261107-1612.tar.gz';

// GET - Download clean backup archive (admin only, temporary endpoint)
export async function GET(request) {
  try {
    // Verify admin authorization via JWT
    const user = getUserFromRequest(request);
    if (!user || (user.email !== ADMIN_EMAIL && user.role !== 'admin')) {
      return NextResponse.json({ error: 'Non autorizzato' }, { status: 401 });
    }

    // Check file exists
    if (!fs.existsSync(BACKUP_FILE)) {
      return NextResponse.json(
        { error: 'File di backup non trovato', path: BACKUP_FILE },
        { status: 404 }
      );
    }

    const stat = fs.statSync(BACKUP_FILE);
    const fileBuffer = fs.readFileSync(BACKUP_FILE);

    return new NextResponse(fileBuffer, {
      status: 200,
      headers: {
        'Content-Type': 'application/gzip',
        'Content-Disposition': `attachment; filename="${DOWNLOAD_NAME}"`,
        'Content-Length': String(stat.size),
        'Cache-Control': 'no-store, no-cache, must-revalidate, private',
      },
    });
  } catch (error) {
    console.error('Error serving backup download:', error);
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}

// HEAD - Check file availability / size (admin only)
export async function HEAD(request) {
  try {
    const user = getUserFromRequest(request);
    if (!user || (user.email !== ADMIN_EMAIL && user.role !== 'admin')) {
      return new NextResponse(null, { status: 401 });
    }
    if (!fs.existsSync(BACKUP_FILE)) {
      return new NextResponse(null, { status: 404 });
    }
    const stat = fs.statSync(BACKUP_FILE);
    return new NextResponse(null, {
      status: 200,
      headers: {
        'Content-Type': 'application/gzip',
        'Content-Length': String(stat.size),
      },
    });
  } catch (error) {
    return new NextResponse(null, { status: 500 });
  }
}
