import { NextResponse } from 'next/server';
import { getUserFromRequest } from '@/lib/auth';
import { getCollection } from '@/lib/db';
import { corsHeaders } from './modules/constants';
import { sendTestEmail } from '@/lib/email';

// Import all module handlers
import { handleAuthGet, handleAuthPost } from './modules/auth';
import { handleLabGet, handleLabPost } from './modules/lab';
import { handleAdminGet, handleAdminPost, handleAdminDelete } from './modules/admin';
import { handleClinicGet, handleClinicPost } from './modules/clinic';
import { handleAppointmentsGet, handleAppointmentsPost, handleAppointmentsPut, handleAppointmentsDelete } from './modules/appointments';
import { handleDataGet, handleDataPost, handleDataPut, handleDataDelete } from './modules/data';
import { handleRewardsGet, handleRewardsPost } from './modules/rewards';
import { handlePaymentsGet, handlePaymentsPost } from './modules/payments';
import { handleSettingsGet, handleSettingsPost, handleSettingsPut } from './modules/settings';
import { handlePrescriptionsGet, handlePrescriptionsPost, handlePrescriptionsPut, handlePrescriptionsDelete } from './modules/prescriptions';
import { handleHealthPlansGet, handleHealthPlansPost, handleHealthPlansPut, handleHealthPlansDelete } from './modules/healthplans';
import { handlePassportGet, handlePassportPost, handlePassportPut, handlePassportDelete } from './modules/passport';
import { handleAutopilotGet } from './modules/autopilot';
import { handleFragilePatientsGet } from './modules/fragile-patients';
import { handleEstimatesGet, handleEstimatesPost, handleEstimatesPut } from './modules/estimates';
import { handleRoiDashboardGet } from './modules/roi-dashboard';
import { handleConnectGet, handleConnectPost } from './modules/connect';

// CORS preflight handler
export async function OPTIONS() {
  return NextResponse.json({}, { headers: corsHeaders });
}

// ==================== PILOT AUTHORIZATION GUARD (Rilascio 0) ====================
//
// If an Authorization: Bearer <token> header is present, verify that the user
// referenced by the token still exists in the DB AND has `pilotAuthorized: true`.
// Otherwise reject the request with 401 BEFORE dispatching to any handler.
//
// This enforces that revoking `pilotAuthorized` on a user kills their open
// session at the very next protected API call, not only on `/api/auth/me`.
//
// Paths that MUST remain usable without pilot authorization (public
// unauthenticated flows) are listed below. Login itself is listed because the
// caller does not send a token; the per-handler login code then enforces
// pilotAuthorized on the user record after verifying the password.
//
const PILOT_GUARD_BYPASS_PATHS = new Set([
  'health',
  'auth/login',
  'auth/register',       // already returns 403 pilotClosed; no auth needed
  'auth/forgot-password',
  'auth/reset-password',
  'auth/verify-email',
  'auth/resend-verification',
  'labs/register',       // already returns 403 pilotClosed
  'email/test',
  'webhook/stripe',
]);

function isBypassPath(path) {
  if (PILOT_GUARD_BYPASS_PATHS.has(path)) return true;
  // Public lab profile pages (e.g. labs/profile/:slug) remain readable without auth
  if (path.startsWith('labs/profile/')) return true;
  if (path.startsWith('labs/directory')) return true;
  // Public pre-visit / consent flows use their own token-in-query auth
  if (path.startsWith('previsit/') || path.startsWith('consents/')) return true;
  // Public invite acceptance landing (auth not yet established)
  if (path.startsWith('connect/invitations/')) return true;
  return false;
}

async function enforcePilotGuard(path, request) {
  if (isBypassPath(path)) return null;
  const authHeader = request.headers.get('authorization');
  if (!authHeader || !authHeader.startsWith('Bearer ')) return null; // no token → let per-handler auth decide
  const payload = getUserFromRequest(request);
  if (!payload || !payload.id) {
    return NextResponse.json({ error: 'Token non valido' }, { status: 401, headers: corsHeaders });
  }
  try {
    const users = await getCollection('users');
    const dbUser = await users.findOne(
      { id: payload.id },
      { projection: { pilotAuthorized: 1, role: 1, email: 1 } }
    );
    if (!dbUser) {
      return NextResponse.json(
        { error: 'Account non trovato o non più autorizzato' },
        { status: 401, headers: corsHeaders }
      );
    }
    if (dbUser.pilotAuthorized !== true) {
      return NextResponse.json(
        { error: 'Account non autorizzato al pilot', pilotRevoked: true },
        { status: 401, headers: corsHeaders }
      );
    }
    return null; // guard passed
  } catch (err) {
    console.error('Pilot guard error:', err);
    return NextResponse.json({ error: 'Errore di autenticazione' }, { status: 500, headers: corsHeaders });
  }
}

// ==================== GET ====================
export async function GET(request, { params }) {
  const path = params?.path?.join('/') || '';
  try {
    // Pilot authorization guard (Rilascio 0): rejects revoked/non-authorized sessions
    const guardRes = await enforcePilotGuard(path, request);
    if (guardRes) return guardRes;

    // Health check
    if (path === 'health') {
      return NextResponse.json({ status: 'ok', timestamp: new Date().toISOString() }, { headers: corsHeaders });
    }

    // Delegate to modules in order
    const handlers = [
      handleAuthGet,
      handleAppointmentsGet,
      handlePrescriptionsGet,
      handleHealthPlansGet,
      handleDataGet,
      handlePaymentsGet,
      handleSettingsGet,
      handleRewardsGet,
      handleClinicGet,
      handleLabGet,
      handleAutopilotGet,
      handleFragilePatientsGet,
      handleEstimatesGet,
      handleRoiDashboardGet,
      handleAdminGet,
      handlePassportGet,
      handleConnectGet,
    ];

    for (const handler of handlers) {
      const result = await handler(path, request);
      if (result) return result;
    }

    return NextResponse.json({ error: 'Route non trovata' }, { status: 404, headers: corsHeaders });
  } catch (error) {
    console.error('GET Error:', error);
    return NextResponse.json({ error: error.message }, { status: 500, headers: corsHeaders });
  }
}

// ==================== POST ====================
export async function POST(request, { params }) {
  const path = params?.path?.join('/') || '';
  try {
    // Pilot authorization guard (Rilascio 0)
    const guardRes = await enforcePilotGuard(path, request);
    if (guardRes) return guardRes;

    // Webhook routes don't parse JSON body
    if (path === 'webhook/stripe') {
      const result = await handlePaymentsPost(path, request, {});
      if (result) return result;
    }

    const body = await request.json().catch(() => ({}));

    // Test email endpoint (no auth required for testing)
    if (path === 'email/test') {
      const to = body.to || 'info@vetbuddy.it';
      const result = await sendTestEmail(to);
      if (result.success) {
        return NextResponse.json({ success: true, message: `Email di test inviata a ${to}`, id: result.id }, { headers: corsHeaders });
      } else {
        return NextResponse.json({ success: false, error: result.error }, { status: 500, headers: corsHeaders });
      }
    }

    const handlers = [
      handleSettingsPost,    // waitlist, invite-clinic, automations, video-consult, reviews
      handleAuthPost,        // login, register, reset password
      handleAppointmentsPost, // appointments, google calendar
      handlePrescriptionsPost, // prescriptions REV
      handleHealthPlansPost, // health plans
      handleDataPost,        // documents, messages, staff, pets, owners, vaccinations
      handlePaymentsPost,    // stripe checkout, stripe settings
      handleRewardsPost,     // rewards types, assign, redeem, use
      handleClinicPost,      // clinic-specific routes
      handleLabPost,         // lab routes
      handleEstimatesPost,   // estimates routes
      handleAdminPost,       // admin routes
      handlePassportPost,    // passport routes
      handleConnectPost,     // VetBuddy Connect: invitations, claim, etc.
    ];

    for (const handler of handlers) {
      const result = await handler(path, request, body);
      if (result) return result;
    }

    return NextResponse.json({ error: 'Route non trovata' }, { status: 404, headers: corsHeaders });
  } catch (error) {
    console.error('POST Error:', error);
    return NextResponse.json({ error: error.message }, { status: 500, headers: corsHeaders });
  }
}

// ==================== PUT ====================
export async function PUT(request, { params }) {
  const path = params?.path?.join('/') || '';
  try {
    // Pilot authorization guard (Rilascio 0)
    const guardRes = await enforcePilotGuard(path, request);
    if (guardRes) return guardRes;

    const user = getUserFromRequest(request);
    if (!user) {
      return NextResponse.json({ error: 'Non autorizzato' }, { status: 401, headers: corsHeaders });
    }
    const body = await request.json();

    // Delegate to modules
    const handlers = [
      handleAppointmentsPut,
      handlePrescriptionsPut,
      handleHealthPlansPut,
      handlePassportPut,
      handleDataPut,
      handleSettingsPut,
      handleEstimatesPut,
    ];

    for (const handler of handlers) {
      const result = await handler(path, request, user, body);
      if (result) return result;
    }

    // Lab PUT handler has different signature
    const { handleLabPut } = await import('./modules/lab');
    if (handleLabPut) {
      const labResult = await handleLabPut(path, request, body);
      if (labResult) return labResult;
    }

    return NextResponse.json({ error: 'Route non trovata' }, { status: 404, headers: corsHeaders });
  } catch (error) {
    console.error('PUT Error:', error);
    return NextResponse.json({ error: error.message }, { status: 500, headers: corsHeaders });
  }
}

// ==================== DELETE ====================
export async function DELETE(request, { params }) {
  const path = params?.path?.join('/') || '';
  try {
    // Pilot authorization guard (Rilascio 0)
    const guardRes = await enforcePilotGuard(path, request);
    if (guardRes) return guardRes;

    const user = getUserFromRequest(request);
    if (!user) {
      return NextResponse.json({ error: 'Non autorizzato' }, { status: 401, headers: corsHeaders });
    }

    // Delegate to modules
    const adminResult = await handleAdminDelete(path, request);
    if (adminResult) return adminResult;

    const healthPlansResult = await handleHealthPlansDelete(path, request, user);
    if (healthPlansResult) return healthPlansResult;

    const prescriptionResult = await handlePrescriptionsDelete(path, request, user);
    if (prescriptionResult) return prescriptionResult;

    const appointmentResult = await handleAppointmentsDelete(path, request, user);
    if (appointmentResult) return appointmentResult;

    const dataResult = await handleDataDelete(path, request, user);
    if (dataResult) return dataResult;

    const passportResult = await handlePassportDelete(path, request, user);
    if (passportResult) return passportResult;

    return NextResponse.json({ error: 'Route non trovata' }, { status: 404, headers: corsHeaders });
  } catch (error) {
    console.error('DELETE Error:', error);
    return NextResponse.json({ error: error.message }, { status: 500, headers: corsHeaders });
  }
}
