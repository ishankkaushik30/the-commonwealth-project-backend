/**
 * The Wealth Project — Step 0 Onboarding Gate & Tier-Scaled Conviction Table
 * Parent Legal Entity: J Qube Innovations Private Limited
 * Phase 2 & Tab 4B: "Spend & Earn" Intelligence Gateway
 */

import React, { useEffect, useState } from 'react';
import { apiClient } from '../api/client';
import { OnboardingGateResponse } from '../api/types';
import { formatInr } from '../utils/currencyFormatter';
import { useApp } from '../context/AppContext';

interface Step0Props {
  onPledgeSuccess?: () => void;
}

export const Step0OnboardingGate: React.FC<Step0Props> = ({ onPledgeSuccess }) => {
  const {
    locale,
    mode,
    isPledgeAcknowledged,
    setIsPledgeAcknowledged,
    monthlyIncomeTier,
    setMonthlyIncomeTier,
  } = useApp();

  const [gateData, setGateData] = useState<OnboardingGateResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [checkboxChecked, setCheckboxChecked] = useState(false);
  const [pledging, setPledging] = useState(false);
  const [resetting, setResetting] = useState(false);
  const [statusMessage, setStatusMessage] = useState<{ text: string; type: 'success' | 'error' } | null>(null);

  // Fetch Onboarding Gate from backend
  const fetchOnboardingGate = async (tier = monthlyIncomeTier) => {
    try {
      setLoading(true);
      setStatusMessage(null);
      const res = await apiClient.getOnboardingGate(tier);
      setGateData(res);
      setIsPledgeAcknowledged(res.sanity_pledge_ack);
      if (res.sanity_pledge_ack) {
        setCheckboxChecked(true);
      }
    } catch (err: any) {
      setStatusMessage({ text: `Failed to fetch gate: ${err.message}`, type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchOnboardingGate(monthlyIncomeTier);
  }, [monthlyIncomeTier, locale, mode]);

  // Handle Sanity Pledge Submission
  const handlePledgeSubmit = async () => {
    if (!checkboxChecked) {
      setStatusMessage({ text: 'Please check the pledge agreement box to proceed.', type: 'error' });
      return;
    }

    try {
      setPledging(true);
      setStatusMessage(null);
      const res = await apiClient.recordSanityPledge(true, 'TWP_30_50_V1');
      setIsPledgeAcknowledged(true);
      setStatusMessage({
        text: res.message || 'Sanity Pledge TWP_30_50_V1 successfully recorded!',
        type: 'success',
      });
      fetchOnboardingGate(monthlyIncomeTier);
      if (onPledgeSuccess) onPledgeSuccess();
    } catch (err: any) {
      setStatusMessage({ text: `Pledge Failed: ${err.message}`, type: 'error' });
    } finally {
      setPledging(false);
    }
  };

  // Handle Reset Pledge (For QA Walkthroughs / TC-CC-001)
  const handleResetPledge = async () => {
    try {
      setResetting(true);
      setStatusMessage(null);
      await apiClient.resetSanityPledge();
      setIsPledgeAcknowledged(false);
      setCheckboxChecked(false);
      setStatusMessage({
        text: 'Sanity Pledge reset. Downstream panels locked (TC-CC-001 active).',
        type: 'success',
      });
      fetchOnboardingGate(monthlyIncomeTier);
    } catch (err: any) {
      setStatusMessage({ text: `Reset Failed: ${err.message}`, type: 'error' });
    } finally {
      setResetting(false);
    }
  };

  const isTier1 = monthlyIncomeTier === 'TIER_1_UP_TO_20K';
  const conviction = gateData?.conviction_table;

  return (
    <div className="twp-card" style={{ border: '2px solid var(--twp-gold)', position: 'relative' }}>
      {/* 1. ₹0 COMMISSION FIDUCIARY TRUST BADGE */}
      <div
        style={{
          backgroundColor: 'var(--twp-gold-light)',
          borderBottom: '1px solid rgba(197, 160, 89, 0.3)',
          padding: '12px 16px',
          margin: '-20px -20px 20px -20px',
          borderRadius: 'var(--radius-md) var(--radius-md) 0 0',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '10px',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <span style={{ fontSize: '1.4rem' }}>🛡️</span>
          <div>
            <div style={{ fontSize: '0.85rem', fontWeight: 700, color: '#785A1D', letterSpacing: '0.02em' }}>
              ₹0 COMMISSION TRUST BADGE — 100% UNBIASED FIDUCIARY GUIDANCE
            </div>
            <div style={{ fontSize: '0.75rem', color: '#8C6C26' }}>
              The Wealth Project charges ₹0 referral fees. We accept 0% commission from banks or card issuers; recommendations are 100% mathematical Net ROI.
            </div>
          </div>
        </div>

        <span
          style={{
            fontSize: '0.72rem',
            backgroundColor: '#FFFFFF',
            color: 'var(--twp-gold)',
            padding: '4px 10px',
            borderRadius: '9999px',
            fontWeight: 700,
            border: '1px solid var(--twp-gold)',
          }}
        >
          Parent: J Qube Innovations Private Limited
        </span>
      </div>

      {/* Card Header & Tier Selector */}
      <div className="twp-card-header">
        <div>
          <h2 className="twp-card-title">
            <span>⚖️</span> Step 0: Onboarding Gate & Conviction Table
          </h2>
          <div className="twp-card-subtitle">
            Section 2.1 & 7.1: Conviction math dynamically scaled by Monthly Income Tier
          </div>
        </div>

        {/* Tier Selector Dropdown */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontSize: '0.8rem', fontWeight: 600 }}>Income Tier:</span>
          <select
            value={monthlyIncomeTier}
            disabled={loading}
            onChange={(e) => {
              const newTier = e.target.value;
              setMonthlyIncomeTier(newTier);
              fetchOnboardingGate(newTier);
            }}
            className="form-select"
            style={{ width: 'auto', fontWeight: 600, fontSize: '0.82rem' }}
          >
            <option value="TIER_1_UP_TO_20K">Tier 1: Up to ₹20k (Student / Credit Builder)</option>
            <option value="TIER_2_20K_TO_50K">Tier 2: ₹20k - ₹50k (Essentials & Utilities)</option>
            <option value="TIER_3_50K_TO_1_5L">Tier 3: ₹50k - ₹1.5L (Lifestyle & Mid-Travel)</option>
            <option value="TIER_4_1_5L_TO_3L">Tier 4: ₹1.5L - ₹3L (Premium Travel & Dining)</option>
            <option value="TIER_5_3L_PLUS">Tier 5: ₹3L+ (Ultra HNW & Luxury Points)</option>
          </select>
          <button
            onClick={() => fetchOnboardingGate(monthlyIncomeTier)}
            disabled={loading}
            className="twp-btn twp-btn-secondary"
            style={{ padding: '4px 8px', fontSize: '0.75rem' }}
            title="Refresh conviction table"
          >
            {loading ? '...' : '⟳'}
          </button>
        </div>
      </div>

      {/* Status Alert Banner */}
      {statusMessage && (
        <div
          style={{
            padding: '10px 14px',
            borderRadius: 'var(--radius-sm)',
            marginBottom: '16px',
            fontSize: '0.85rem',
            backgroundColor: statusMessage.type === 'error' ? 'var(--zone-red-bg)' : 'var(--zone-green-bg)',
            color: statusMessage.type === 'error' ? 'var(--zone-red-text)' : 'var(--zone-green-text)',
            border: `1px solid ${statusMessage.type === 'error' ? 'var(--zone-red-border)' : 'var(--zone-green-border)'}`,
          }}
        >
          {statusMessage.text}
        </div>
      )}

      {/* 2. DYNAMIC TIER-SCALED CONVICTION TABLE */}
      {conviction && (
        <div style={{ marginBottom: '22px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
            <h3 style={{ fontSize: '0.95rem', fontWeight: 700 }}>
              Everyday Spend Optimization Matrix ({conviction.target_spend_profile})
            </h3>
            <span className="badge-tag">
              Net ROI: {conviction.effective_return_rate_pct}%
            </span>
          </div>

          {/* Everyday Spend Comparison: Cash/Debit vs Strategic Credit Card */}
          <div style={{ overflowX: 'auto', marginBottom: '16px' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.82rem' }}>
              <thead>
                <tr style={{ backgroundColor: 'var(--twp-warm-ivory)', borderBottom: '2px solid var(--twp-border)' }}>
                  <th style={{ padding: '10px', textAlign: 'left' }}>Spend Category & Method</th>
                  <th style={{ padding: '10px', textAlign: 'right' }}>Monthly Spend</th>
                  <th style={{ padding: '10px', textAlign: 'right' }}>Annual Spends</th>
                  <th style={{ padding: '10px', textAlign: 'right' }}>Annual Net Benefit</th>
                  <th style={{ padding: '10px', textAlign: 'right' }}>Effective ROI</th>
                  <th style={{ padding: '10px', textAlign: 'left' }}>5-Year Impact & Credit Growth</th>
                </tr>
              </thead>
              <tbody>
                {/* Cash/Debit Baseline Row */}
                <tr style={{ borderBottom: '1px solid var(--twp-border)', backgroundColor: '#F9FAFB' }}>
                  <td style={{ padding: '10px' }}>
                    <strong style={{ color: 'var(--twp-muted-gray)' }}>Cash, UPI from Bank, or Debit Card</strong>
                    <div style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)' }}>Default unoptimized consumer behavior</div>
                  </td>
                  <td style={{ padding: '10px', textAlign: 'right', color: 'var(--twp-muted-gray)' }}>
                    {formatInr(conviction.typical_annual_spend_inr / 12)}
                  </td>
                  <td style={{ padding: '10px', textAlign: 'right', color: 'var(--twp-muted-gray)' }}>
                    {formatInr(conviction.typical_annual_spend_inr)}
                  </td>
                  <td style={{ padding: '10px', textAlign: 'right', color: 'var(--zone-red-text)', fontWeight: 600 }}>
                    ₹0 (No returns)
                  </td>
                  <td style={{ padding: '10px', textAlign: 'right', color: 'var(--twp-muted-gray)' }}>
                    0.0%
                  </td>
                  <td style={{ padding: '10px', color: 'var(--twp-muted-gray)' }}>
                    Zero credit age built; inflation erodes purchasing power
                  </td>
                </tr>

                {/* Optimized Credit Card Row */}
                <tr style={{ borderBottom: '1px solid var(--twp-border)', backgroundColor: 'var(--twp-soft-mint)' }}>
                  <td style={{ padding: '10px' }}>
                    <strong style={{ color: 'var(--zone-green-text)' }}>Strategic Credit Card (100% TAD on time)</strong>
                    <div style={{ fontSize: '0.72rem', color: 'var(--zone-green-text)' }}>With The Wealth Project fiduciary routing</div>
                  </td>
                  <td style={{ padding: '10px', textAlign: 'right', fontWeight: 600 }}>
                    {formatInr(conviction.typical_annual_spend_inr / 12)}
                  </td>
                  <td style={{ padding: '10px', textAlign: 'right', fontWeight: 600 }}>
                    {formatInr(conviction.typical_annual_spend_inr)}
                  </td>
                  <td style={{ padding: '10px', textAlign: 'right', color: 'var(--zone-green-text)', fontWeight: 700, fontSize: '0.9rem' }}>
                    +{formatInr(conviction.expected_annual_net_benefit_inr)}
                  </td>
                  <td style={{ padding: '10px', textAlign: 'right', color: 'var(--zone-green-text)', fontWeight: 700 }}>
                    +{conviction.effective_return_rate_pct}%
                  </td>
                  <td style={{ padding: '10px', color: 'var(--twp-dark-slate)' }}>
                    <strong>+{formatInr(conviction.expected_annual_net_benefit_inr * 5)}</strong> 5-yr net profit + <strong>750+ CIBIL score</strong>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          {/* Tier-Specific Guardrail Highlights */}
          <div
            style={{
              padding: '12px 16px',
              borderRadius: 'var(--radius-sm)',
              backgroundColor: isTier1 ? 'var(--twp-warm-ivory)' : 'var(--twp-soft-mint)',
              border: `1px solid ${isTier1 ? 'var(--twp-gold)' : 'var(--twp-border)'}`,
              marginBottom: '18px',
            }}
          >
            <div style={{ fontSize: '0.825rem', fontWeight: 700, marginBottom: '6px', color: 'var(--twp-dark-slate)' }}>
              {isTier1
                ? 'Entry Tier Guidance (Zero-Fee & Credit Builder Hygiene):'
                : `Tier Capitalization Highlights (${conviction.income_tier}):`}
            </div>
            <ul style={{ paddingLeft: '18px', fontSize: '0.8rem', lineHeight: 1.6, color: 'var(--twp-dark-slate)' }}>
              {conviction.capitalization_highlights.map((item: string, idx: number) => (
                <li key={idx}>
                  <strong>{item}</strong>
                </li>
              ))}
            </ul>
            {isTier1 && (
              <div style={{ marginTop: '8px', fontSize: '0.75rem', color: '#854D0E', fontStyle: 'italic' }}>
                Note: In Tier 1, recommendations strictly avoid high-fee cards, air-miles, or airport lounge pitches, focusing entirely on zero annual fees, secured FD credit-building, and debt-trap prevention.
              </div>
            )}
          </div>
        </div>
      )}

      {/* 3. FIVE NON-NEGOTIABLE SANITY GUARDRAILS (LOCALIZED) */}
      <div style={{ marginBottom: '22px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
          <h3 style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--twp-dark-slate)' }}>
            Mandatory 5 Sanity Guardrails ({locale.toUpperCase()}):
          </h3>
          <span style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
            Spec Version: TWP_30_50_V1
          </span>
        </div>

        <div style={{ display: 'grid', gap: '8px' }}>
          {gateData?.sanity_rules.map((rule, idx) => {
            const ruleNum = idx + 1;
            let icon = '📌';
            if (ruleNum === 1) icon = '🛡️';
            if (ruleNum === 2) icon = '💳';
            if (ruleNum === 3) icon = '⚓';
            if (ruleNum === 4) icon = '📱';
            if (ruleNum === 5) icon = '⚖️';

            return (
              <div
                key={idx}
                style={{
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: '10px',
                  padding: '10px 12px',
                  backgroundColor: '#FFFFFF',
                  border: '1px solid var(--twp-border)',
                  borderRadius: 'var(--radius-sm)',
                }}
              >
                <span style={{ fontSize: '1.1rem', marginTop: '-2px' }}>{icon}</span>
                <div style={{ fontSize: '0.825rem', lineHeight: 1.5, color: 'var(--twp-dark-slate)' }}>
                  <strong>Rule {ruleNum}:</strong> {rule}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* 4. SANITY PLEDGE AGREEMENT & PRIMARY CTA */}
      <div
        style={{
          padding: '16px',
          borderRadius: 'var(--radius-sm)',
          backgroundColor: isPledgeAcknowledged ? 'var(--zone-green-bg)' : 'var(--twp-warm-ivory)',
          border: `1px solid ${isPledgeAcknowledged ? 'var(--zone-green-border)' : 'var(--twp-border)'}`,
          display: 'flex',
          flexDirection: 'column',
          gap: '12px',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
          <label style={{ display: 'flex', alignItems: 'center', gap: '10px', cursor: isPledgeAcknowledged ? 'default' : 'pointer' }}>
            <input
              type="checkbox"
              checked={checkboxChecked}
              disabled={isPledgeAcknowledged}
              onChange={(e) => setCheckboxChecked(e.target.checked)}
              style={{ width: '18px', height: '18px', cursor: 'pointer' }}
            />
            <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--twp-dark-slate)' }}>
              {locale === 'hi'
                ? 'मैं इन 5 नियमों का पालन करने और कभी भी मिनिमम ड्यू (MAD) न चुकाने का संकल्प लेता/लेती हूँ (TWP_30_50_V1)'
                : 'I solemnly pledge to follow the 5 Sanity Rules, pay 100% TAD, and maintain credit discipline (TWP_30_50_V1)'}
            </span>
          </label>

          <span className={`zone-badge ${isPledgeAcknowledged ? 'zone-green' : 'zone-amber'}`}>
            {isPledgeAcknowledged ? '✓ Gate Unlocked' : '🔒 Progression Blocked'}
          </span>
        </div>

        {/* CTA and Test Actions */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px', marginTop: '6px' }}>
          <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
            Session: <strong>{mode === 'guest' ? 'Ephemeral Guest Mode (Zero DB Writes)' : 'Authenticated User (Postgres Consent Ledger)'}</strong>
            {gateData?.sanity_pledge_ack_at && ` • Acked At: ${new Date(gateData.sanity_pledge_ack_at).toLocaleTimeString()}`}
          </div>

          <div style={{ display: 'flex', gap: '10px' }}>
            {isPledgeAcknowledged ? (
              <button
                onClick={handleResetPledge}
                disabled={resetting}
                className="twp-btn twp-btn-secondary"
                style={{ fontSize: '0.8rem' }}
                title="Reset pledge to test TC-CC-001 progression blocking"
              >
                {resetting ? 'Resetting...' : '↺ Reset Pledge (Retest Gate)'}
              </button>
            ) : (
              <button
                onClick={handlePledgeSubmit}
                disabled={pledging || !checkboxChecked}
                className="twp-btn twp-btn-primary"
                style={{ padding: '10px 20px', fontSize: '0.9rem', fontWeight: 700 }}
              >
                {pledging
                  ? 'Recording Pledge...'
                  : locale === 'hi'
                  ? 'मेरा Spend & Earn विश्लेषण शुरू करें →'
                  : 'Start My Spend & Earn Analysis →'}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
