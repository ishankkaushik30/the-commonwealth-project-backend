/**
 * The Wealth Project — Navbar & Session Controls
 * Parent Legal Entity: J Qube Innovations Private Limited
 */

import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { apiClient } from '../api/client';
import { SupportedLocale } from '../api/types';

export const Navbar: React.FC = () => {
  const {
    mode,
    setMode,
    token,
    setToken,
    guestSessionId,
    resetGuestSession,
    locale,
    setLocale,
    setIsInspectorOpen,
    logs,
  } = useApp();

  const [isGeneratingToken, setIsGeneratingToken] = useState(false);

  const handleGenerateDevToken = async () => {
    try {
      setIsGeneratingToken(true);
      const res = await apiClient.createDevToken();
      setToken(res.access_token);
      alert('Authenticated JWT session created successfully!');
    } catch (err: any) {
      alert('Failed to generate dev token: ' + err.message);
    } finally {
      setIsGeneratingToken(false);
    }
  };

  const handleLogout = () => {
    setToken(null);
    setMode('guest');
  };

  return (
    <header
      style={{
        backgroundColor: '#FFFFFF',
        borderBottom: '1px solid var(--twp-border)',
        padding: '12px 24px',
        position: 'sticky',
        top: 0,
        zIndex: 100,
        boxShadow: 'var(--shadow-sm)',
      }}
    >
      <div
        style={{
          maxWidth: '1280px',
          margin: '0 auto',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '12px',
        }}
      >
        {/* Brand identity */}
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ fontSize: '1.4rem' }}>💳</span>
            <span style={{ fontSize: '1.15rem', fontWeight: 700, color: 'var(--twp-dark-slate)' }}>
              The Wealth Project
            </span>
            <span
              style={{
                fontSize: '0.7rem',
                backgroundColor: 'var(--twp-gold-light)',
                color: 'var(--twp-gold)',
                padding: '2px 8px',
                borderRadius: '4px',
                fontWeight: 600,
                border: '1px solid rgba(197, 160, 89, 0.3)',
              }}
            >
              Test Harness
            </span>
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
            Parent: J Qube Innovations Private Limited • Indian Sovereignty (ap-south-1)
          </div>
        </div>

        {/* Controls: Mode, Language, Inspector */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px', flexWrap: 'wrap' }}>
          {/* Locale Switcher */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ fontSize: '0.8rem', color: 'var(--twp-muted-gray)' }}>Lang:</span>
            <select
              value={locale}
              onChange={(e) => setLocale(e.target.value as SupportedLocale)}
              className="form-select"
              style={{ padding: '4px 8px', fontSize: '0.8rem', width: 'auto' }}
            >
              <option value="en">English (en)</option>
              <option value="hi">हिंदी (hi)</option>
              <option value="hinglish">Hinglish</option>
            </select>
          </div>

          {/* Session Mode Selector */}
          <div
            style={{
              display: 'flex',
              backgroundColor: 'var(--twp-soft-mint)',
              borderRadius: 'var(--radius-sm)',
              padding: '2px',
              border: '1px solid var(--twp-border)',
            }}
          >
            <button
              onClick={() => {
                setMode('guest');
              }}
              style={{
                padding: '4px 10px',
                fontSize: '0.8rem',
                fontWeight: 600,
                borderRadius: '4px',
                border: 'none',
                cursor: 'pointer',
                backgroundColor: mode === 'guest' ? '#FFFFFF' : 'transparent',
                color: mode === 'guest' ? 'var(--twp-dark-slate)' : 'var(--twp-muted-gray)',
                boxShadow: mode === 'guest' ? 'var(--shadow-sm)' : 'none',
              }}
            >
              Guest Mode
            </button>
            <button
              onClick={() => {
                if (!token) {
                  handleGenerateDevToken();
                } else {
                  setMode('authenticated');
                }
              }}
              disabled={isGeneratingToken}
              style={{
                padding: '4px 10px',
                fontSize: '0.8rem',
                fontWeight: 600,
                borderRadius: '4px',
                border: 'none',
                cursor: 'pointer',
                backgroundColor: mode === 'authenticated' ? '#FFFFFF' : 'transparent',
                color: mode === 'authenticated' ? 'var(--twp-gold)' : 'var(--twp-muted-gray)',
                boxShadow: mode === 'authenticated' ? 'var(--shadow-sm)' : 'none',
              }}
            >
              {isGeneratingToken ? 'Authenticating...' : 'Auth Mode'}
            </button>
          </div>

          {/* Session Details */}
          {mode === 'guest' ? (
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.75rem' }}>
              <span className="badge-tag" title={guestSessionId}>
                X-Guest: {guestSessionId.substring(0, 12)}...
              </span>
              <button
                onClick={resetGuestSession}
                className="twp-btn twp-btn-secondary"
                style={{ padding: '2px 6px', fontSize: '0.7rem' }}
                title="Generate new guest session ID"
              >
                Reset
              </button>
            </div>
          ) : (
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.75rem' }}>
              <span
                style={{
                  backgroundColor: 'var(--twp-gold-light)',
                  color: 'var(--twp-gold)',
                  padding: '2px 8px',
                  borderRadius: '4px',
                  fontWeight: 600,
                  fontSize: '0.75rem',
                }}
              >
                JWT Active
              </span>
              <button
                onClick={handleLogout}
                className="twp-btn twp-btn-secondary"
                style={{ padding: '2px 6px', fontSize: '0.7rem' }}
              >
                Sign Out
              </button>
            </div>
          )}

          {/* Open Inspector Button */}
          <button
            onClick={() => setIsInspectorOpen(true)}
            className="twp-btn twp-btn-secondary"
            style={{ padding: '5px 10px', fontSize: '0.8rem' }}
          >
            ⚡ Inspector ({logs.length})
          </button>
        </div>
      </div>
    </header>
  );
};
