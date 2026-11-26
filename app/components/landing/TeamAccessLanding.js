'use client';

import { Button } from '@/components/ui/button';
import NewBrandLogo from '@/app/components/shared/NewBrandLogo';
import { LogIn, Lock } from 'lucide-react';

/**
 * Rilascio 0 — Landing per visitatori NON autenticati.
 *
 * Mostra: logo, titolo "Accesso Team", testo pilot, azione "Accedi".
 * Nessun pulsante di registrazione, nessuna scelta di ruolo, nessun form di iscrizione.
 *
 * Progettata mobile‑first (iPhone) e scalabile su desktop.
 */
export default function TeamAccessLanding({ onLogin }) {
  const goLogin = () => {
    // Il pulsante "Accedi" deve SEMPRE portare alla pagina di login.
    // onLogin è pensato per essere invocato DOPO un login riuscito (con userData);
    // qui ci basta navigare, così l'AuthForm può gestire il flusso.
    if (typeof window !== 'undefined') {
      window.location.href = '/login';
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-orange-50 via-white to-rose-50 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="bg-white/80 backdrop-blur rounded-2xl shadow-sm border border-orange-100 p-6 sm:p-8">
          {/* Logo + titolo marchio */}
          <div className="flex flex-col items-center text-center mb-6">
            <NewBrandLogo size="lg" showText={false} />
            <div className="mt-3 text-2xl sm:text-3xl font-bold leading-tight">
              <span className="text-gray-900">vet</span>
              <span className="text-coral-500">buddy</span>
            </div>
          </div>

          {/* Titolo Accesso Team */}
          <div className="text-center mb-5">
            <div className="inline-flex items-center gap-2 bg-coral-50 text-coral-700 border border-coral-200 px-3 py-1 rounded-full text-xs font-medium mb-3">
              <Lock className="w-3.5 h-3.5" />
              Pilot chiuso
            </div>
            <h1 className="text-2xl sm:text-3xl font-bold text-gray-900 leading-tight break-words">
              Accesso Team
            </h1>
          </div>

          {/* Testo pilot */}
          <p className="text-center text-sm sm:text-base text-gray-600 leading-relaxed mb-6">
            VetBuddy è in fase pilota. L'accesso è riservato al team e alle persone già autorizzate.
          </p>

          {/* Azione Accedi */}
          <Button
            onClick={goLogin}
            size="lg"
            className="w-full bg-coral-500 hover:bg-coral-600 text-white"
          >
            <LogIn className="w-4 h-4 mr-2" />
            Accedi
          </Button>

          {/* Nota discreta per chi non ha ancora l'accesso */}
          <p className="text-center text-xs text-gray-400 mt-5">
            Non sei ancora stato invitato? Il team ti contatterà quando apriremo nuovi posti.
          </p>
        </div>
      </div>
    </div>
  );
}
