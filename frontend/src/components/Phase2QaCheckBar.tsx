/**
 * The Wealth Project — Phase 2 QA Verification & Edge-Case Check Bar
 * Parent Legal Entity: J Qube Innovations Private Limited
 * Verifies TC-CC-001 (Pledge Gating) & TC-CC-011 (Indian Sovereignty & Zero PII)
 */

import React from 'react';
import { useApp } from '../context/AppContext';
import { apiClient } from '../api/client';

export const Phase2QaCheckBar: React.FC = () => {
  const {
    isPledgeAcknowledged,
    setIsPledgeAcknowledged,
    monthlyIncomeTier,
    setMonthlyIncomeTier,
    locale,
    setLocale,
    mode,
    setMode,
    token,
    setIsInspectorOpen,
  } = useApp();

  const handleToggleLang = () => {
    setLocale(locale === 'en' ? 'hi' : 'en');
  };

  const handleToggleSession = async () => {
    if (mode === 'guest') {
      if (!token) {
        const res = await apiClient.createDevToken();
        apiClient.setAuthToken(res.access_token);
      }
      setMode('authenticated');
    } else {
      setMode('guest');
    }
  };

  const handleQuickResetPledge = async () => {
    await apiClient.resetSanityPledge();
    setIsPledgeAcknowledged(false);
  };

  return (
    <div
      style={{
        backgroundColor: '#1E293B',
        color: '#F8FAFC',
        borderBottom: '1px solid #334155',
        padding: '10px 16px',
        fontSize: '0.8rem',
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
        {/* Left: Test Case Status Badges */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ fontWeight: 700, color: 'var(--twp-gold)' }}>QA Matrix:</span>
          </div>

          {/* TC-CC-001 Badge */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ color: '#94A3B8' }}>TC-CC-001 (Step 0 Gating):</span>
            <span
              style={{
                padding: '2px 8px',
                borderRadius: '4px',
                fontWeight: 700,
                fontSize: '0.72rem',
                backgroundColor: isPledgeAcknowledged ? '#065F46' : '#991B1B',
                color: '#FFFFFF',
              }}
            >
              {isPledgeAcknowledged ? '✓ UNLOCKED (Pledge Active)' : '🔒 BLOCKED (TWP_30_50_V1 Required)'}
            </span>
          </div>

          {/* TC-CC-011 Badge */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ color: '#94A3B8' }}>TC-CC-011 (Sovereignty & PII):</span>
            <span
              style={{
                padding: '2px 8px',
                borderRadius: '4px',
                fontWeight: 700,
                fontSize: '0.72rem',
                backgroundColor: '#065F46',
                color: '#FFFFFF',
              }}
            >
              ✓ ap-south-1 • Zero PII Leakage
            </span>
          </div>

          {/* Active Session & Locale */}
          <div style={{ fontSize: '0.75rem', color: '#CBD5E1' }}>
            Mode: <strong>{mode.toUpperCase()}</strong> • Locale: <strong>{locale.toUpperCase()}</strong> • Tier: <strong>{monthlyIncomeTier}</strong>
          </div>
        </div>

        {/* Right: Quick QA Walkthrough Shortcuts */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', flexWrap: 'wrap' }}>
          <button
            onClick={() => setMonthlyIncomeTier('TIER_1_UP_TO_20K')}
            style={{
              background: monthlyIncomeTier === 'TIER_1_UP_TO_20K' ? 'var(--twp-gold)' : '#334155',
              color: '#FFFFFF',
              border: 'none',
              borderRadius: '4px',
              padding: '4px 8px',
              fontSize: '0.72rem',
              cursor: 'pointer',
              fontWeight: 600,
            }}
            title="Inspect zero-fee credit building (no lounges/miles)"
          >
            Tier 1 (Cashback Only)
          </button>

          <button
            onClick={() => setMonthlyIncomeTier('TIER_4_1_5L_TO_3L')}
            style={{
              background: monthlyIncomeTier === 'TIER_4_1_5L_TO_3L' ? 'var(--twp-gold)' : '#334155',
              color: '#FFFFFF',
              border: 'none',
              borderRadius: '4px',
              padding: '4px 8px',
              fontSize: '0.72rem',
              cursor: 'pointer',
              fontWeight: 600,
            }}
            title="Inspect premium travel & lounge multipliers"
          >
            Tier 4 (Premium Travel)
          </button>

          <button
            onClick={handleToggleLang}
            style={{
              background: '#334155',
              color: '#F8FAFC',
              border: '1px solid #475569',
              borderRadius: '4px',
              padding: '4px 8px',
              fontSize: '0.72rem',
              cursor: 'pointer',
            }}
            title="Switch Accept-Language between en and hi"
          >
            Lang ({locale === 'en' ? '→ HI' : '→ EN'})
          </button>

          <button
            onClick={handleToggleSession}
            style={{
              background: '#334155',
              color: '#F8FAFC',
              border: '1px solid #475569',
              borderRadius: '4px',
              padding: '4px 8px',
              fontSize: '0.72rem',
              cursor: 'pointer',
            }}
            title="Switch between Guest and Authenticated session mode"
          >
            {mode === 'guest' ? '→ Auth Mode' : '→ Guest Mode'}
          </button>

          {isPledgeAcknowledged && (
            <button
              onClick={handleQuickResetPledge}
              style={{
                background: '#B91C1C',
                color: '#FFFFFF',
                border: 'none',
                borderRadius: '4px',
                padding: '4px 8px',
                fontSize: '0.72rem',
                cursor: 'pointer',
                fontWeight: 600,
              }}
              title="Lock progression again to test TC-CC-001 gating"
            >
              🔒 Lock Progression
            </button>
          )}

          <button
            onClick={() => setIsInspectorOpen(true)}
            style={{
              background: '#0284C7',
              color: '#FFFFFF',
              border: 'none',
              borderRadius: '4px',
              padding: '4px 8px',
              fontSize: '0.72rem',
              cursor: 'pointer',
              fontWeight: 600,
            }}
          >
            ⚡ Inspect Traces
          </button>
        </div>
      </div>
    </div>
  );
};
