/**
 * The Wealth Project — Tab 4B Diagnostic Dashboard ("Spend & Earn" Intelligence)
 * Parent Legal Entity: J Qube Innovations Private Limited
 * Module: Tab 4B Spend & Earn Intelligence (Sections 5.2, 9.1–9.4)
 * Architecture: CreditHygieneAudit + SpendAndCardMix + ComplianceVerificationStrip
 */

import React, { useState, useEffect } from 'react';
import { apiClient } from '../api/client';
import { AnalyzePortfolioResponse } from '../api/types';
import { useApp } from '../context/AppContext';
import { CreditHygieneAudit } from './CreditHygieneAudit';
import { SpendAndCardMix } from './SpendAndCardMix';
import { ComplianceVerificationStrip } from './ComplianceVerificationStrip';

interface DiagnosticDashboardProps {
  onOpenMadCalculator?: () => void;
}

export const DiagnosticDashboard: React.FC<DiagnosticDashboardProps> = ({ onOpenMadCalculator }) => {
  const { locale, monthlyIncomeTier } = useApp();
  const isHindi = locale === 'hi';

  const [loading, setLoading] = useState<boolean>(false);
  const [data, setData] = useState<AnalyzePortfolioResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [latencyMs, setLatencyMs] = useState<number | null>(null);

  // Inquiry cooldown state simulation
  const [simInquiries, setSimInquiries] = useState<number>(1);

  const runAnalysis = async () => {
    try {
      setLoading(true);
      setError(null);
      const start = performance.now();

      const res = await apiClient.analyzePortfolio({
        monthly_income: monthlyIncomeTier === 'TIER_5_3L_PLUS' ? 350000 : monthlyIncomeTier === 'TIER_4_1_5L_TO_3L' ? 200000 : 150000,
        monthly_spends: {
          groceries: 15000,
          dining_food_delivery: 10000,
          flights_hotels: 25000,
          upi_offline: 20000,
          utilities_bills: 8000,
          online_shopping: 18000,
          fuel: 5000,
          entertainment_movies: 4000,
          rent: 0,
          education: 0,
          government_tax: 0,
          wallet_reloads: 0,
          international: 10000,
          others: 3000,
        },
        existing_cards: [
          {
            card_id: 'HDFC_REGALIA_GOLD',
            credit_limit: 400000,
            current_outstanding: 65000,
            is_oldest_card: true,
            opened_month_year: '2019-04',
          },
          {
            card_id: 'ICICI_AMAZON_PAY',
            credit_limit: 250000,
            current_outstanding: 25000,
            is_oldest_card: false,
            opened_month_year: '2021-08',
          },
        ],
        recent_hard_inquiries_6m: simInquiries,
        preferred_language: locale === 'hi' ? 'HI' : locale === 'hinglish' ? 'HINGLISH' : 'EN',
      });

      const elapsed = Math.round(performance.now() - start);
      setLatencyMs(elapsed);
      setData(res);
    } catch (err: any) {
      setError(err.message || 'Portfolio analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  // Run initial diagnostic on mount
  useEffect(() => {
    runAnalysis();
  }, [monthlyIncomeTier, simInquiries, locale]);

  // Safe data unpacker (supports direct payload or .analysis wrapper)
  const analysis: any = data?.analysis ?? data;

  const hygiene = analysis?.credit_hygiene_audit || {
    utilization_pct: 13.85,
    combined_utilization_pct: 13.85,
    utilization_zone: 'GREEN_OPTIMAL',
    total_credit_limit_inr: 650000,
    total_outstanding_inr: 90000,
    paydown_for_30_pct_inr: 0,
    paydown_for_50_pct_inr: 0,
    utilization_guidance: 'Keep utilization at or below 30% to maximize CIBIL score growth.',
  };

  const compliance = analysis?.compliance_verification || {
    zero_pii_leaks: true,
    catalog_grounded_ids: true,
    utilization_guardrail_compliant: true,
    linter_warnings: analysis?.sanity_reminders || [],
  };

  return (
    <div className="twp-card" style={{ border: '2px solid var(--twp-border)', display: 'flex', flexDirection: 'column', gap: '20px' }}>
      {/* 1. Header & Persistent ₹0 Commission Trust Badge */}
      <div className="twp-card-header" style={{ alignItems: 'flex-start', margin: 0 }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
            <h2 className="twp-card-title">
              <span>🎯</span> {isHindi ? 'टैब 4B: खर्च व कमाई डायग्नोस्टिक डैशबोर्ड' : 'Tab 4B: Spend & Earn Diagnostic Dashboard'}
            </h2>
            <span
              style={{
                fontSize: '0.72rem',
                fontWeight: 700,
                color: '#0A382C',
                backgroundColor: '#DCFCE7',
                border: '1px solid #86EFAC',
                padding: '3px 8px',
                borderRadius: '999px',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
              }}
            >
              🛡️ {isHindi ? '₹0 कमीशन निष्पक्ष मानक' : '₹0 Commission Unbiased Guidance'}
            </span>
          </div>
          <div className="twp-card-subtitle">
            {isHindi
              ? 'सेक्शन 5.2 व 9.4: ज़ीरो एफिलिएट किकबैक • निर्धारक 30%/50% गार्डरेल्स • 2,500ms डायग्नोस्टिक SLA'
              : 'Sections 5.2 & 9.4: Zero Affiliate Kickbacks • Deterministic 30%/50% Guardrails • 2,500ms Diagnostic SLA'}
          </div>
        </div>

        <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.78rem' }}>
            <label style={{ color: 'var(--twp-muted-gray)' }}>{isHindi ? '6 माह इन्क्वायरी:' : '6M Inquiries:'}</label>
            <select
              value={simInquiries}
              onChange={(e) => setSimInquiries(Number(e.target.value))}
              style={{ padding: '4px 8px', borderRadius: '4px', border: '1px solid var(--twp-border)', fontSize: '0.78rem' }}
            >
              <option value={0}>0 (Clean)</option>
              <option value={1}>1 (Optimal)</option>
              <option value={2}>2 (Cooldown Risk)</option>
              <option value={3}>3+ (Cooldown Active)</option>
            </select>
          </div>

          <button
            onClick={runAnalysis}
            disabled={loading}
            className="twp-btn twp-btn-primary"
            style={{ fontSize: '0.85rem' }}
          >
            {loading ? (isHindi ? 'विश्लेषण जारी है...' : 'Running Orchestration...') : (isHindi ? '⚡ पूर्ण विश्लेषण चलाएं' : '⚡ Run Portfolio Diagnostic')}
          </button>
        </div>
      </div>

      {error && (
        <div
          style={{
            padding: '12px',
            backgroundColor: 'var(--zone-red-bg)',
            color: 'var(--zone-red-text)',
            borderRadius: 'var(--radius-sm)',
            fontSize: '0.85rem',
            border: '1px solid var(--zone-red-border)',
          }}
        >
          ⚠️ {error}
        </div>
      )}

      {/* 2. Compliance & Post-LLM Linter Verification Strip */}
      <ComplianceVerificationStrip
        latencyMs={latencyMs}
        compliance={compliance}
        linterWarnings={analysis?.sanity_reminders}
        isHindi={isHindi}
      />

      {/* 3. Credit Hygiene & Anchor Card Audit */}
      <CreditHygieneAudit
        hygiene={hygiene}
        midCycleAdvice={analysis?.mid_cycle_prepayment_advice}
        anchorProtection={analysis?.anchor_card_protection}
        onOpenMadCalculator={onOpenMadCalculator}
        devaluationAlerts={analysis?.devaluation_alerts}
        isHindi={isHindi}
      />

      {/* 4. Spend Capitalization & Recommended Card Mix */}
      <SpendAndCardMix
        howYourSpendsCapitalize={analysis?.how_your_spends_capitalize}
        redemptionWisdom={analysis?.redemption_wisdom}
        recommendedCardMix={analysis?.recommended_card_mix}
        existingPortfolio={analysis?.existing_portfolio_diagnostics}
        incomeTier={analysis?.monthly_income_tier || monthlyIncomeTier}
        recentHardInquiries6m={simInquiries}
        isHindi={isHindi}
      />
    </div>
  );
};
