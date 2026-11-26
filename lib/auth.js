import jwt from 'jsonwebtoken';
import bcrypt from 'bcryptjs';
import { getCollection } from '@/lib/db';

const JWT_SECRET = process.env.JWT_SECRET || 'fallback_dev_secret';

export function hashPassword(password) {
  return bcrypt.hashSync(password, 10);
}

export function comparePassword(password, hash) {
  return bcrypt.compareSync(password, hash);
}

export function generateToken(payload) {
  return jwt.sign(payload, JWT_SECRET, { expiresIn: '7d' });
}

export function verifyToken(token) {
  try {
    return jwt.verify(token, JWT_SECRET);
  } catch (error) {
    return null;
  }
}

/**
 * Decodes JWT from Authorization header. Returns the token payload (sync).
 * Does NOT verify that the user still exists or is pilot-authorized.
 * For route-level protection, prefer `getAuthorizedUserFromRequest` (async).
 */
export function getUserFromRequest(request) {
  const authHeader = request.headers.get('authorization');
  if (!authHeader || !authHeader.startsWith('Bearer ')) {
    return null;
  }
  const token = authHeader.substring(7);
  return verifyToken(token);
}

/**
 * Rilascio 0 — pilotAuthorized enforcement.
 *
 * Returns the full user document when:
 *  - the Authorization header carries a valid JWT
 *  - the user still exists in the `users` collection
 *  - the user has `pilotAuthorized === true`
 *
 * Returns `null` otherwise. The caller MUST reject the request with 401
 * when `null` is returned (and a token was present).
 *
 * Intentionally does NOT auto-grant authorization based on role. The `admin`,
 * `clinic`, `owner`, `lab` roles do NOT imply pilot access: that is granted
 * exclusively by the explicit `pilotAuthorized: true` flag.
 */
export async function getAuthorizedUserFromRequest(request) {
  const payload = getUserFromRequest(request);
  if (!payload || !payload.id) return null;
  const users = await getCollection('users');
  const dbUser = await users.findOne(
    { id: payload.id },
    { projection: { password: 0, resetToken: 0, resetExpiry: 0 } }
  );
  if (!dbUser) return null;
  if (dbUser.pilotAuthorized !== true) return null;
  return dbUser;
}
