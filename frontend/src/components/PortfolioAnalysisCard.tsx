/**
 * The Wealth Project — Tab 4B Full Portfolio Diagnostic & Recommendation Card
 * Parent Legal Entity: J Qube Innovations Private Limited
 * Section 5.2 & 9.4: Deterministic Guardrails + Spend Capitalization Coaching
 */

import React, { useState } from 'react';
import { apiClient } from '../api/client';
import { AnalyzePortfolioResponse } from '../api/types';
import { formatInr } from '../utils/currencyFormatter';
import { useApp } from '../context/AppContext';

export const PortfolioAnalysisCard: React.FC = () => {
  const { locale } = useApp();
  const [loading, setLoading] = useState<boolean>(false);
  const [data, setData] = useState<AnalyzePortfolioResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [latencyMs, setLatencyMs] = useState<number | null>(null);

  const runAnalysis = async () => {
    try {
      setLoading(true);
      setError(null);
      const start = performance.now();

      const res = await apiClient.analyzePortfolio({
        monthly_income: 150000,
        monthly_spends: {
          groceries: 15000,
          dining_food_delivery: 10000,
          flights_hotels: 20000,
          upi_offline: 15000,
          utilities_bills: 8000,
          online_shopping: 12000,
          fuel: 5000,
          entertainment_movies: 3000,
          rent: 0,
          education: 0,
          government_tax: 0,
          wallet_reloads: 0,
          international: 0,
          others: 2000,
        },
        existing_cards: [
          {
            card_id: 'HDFC_REGALIA_GOLD',
            credit_limit: 300000,
            current_outstanding: 45000,
            is_oldest_card: true,
            opened_month_year: '2020-03',
          },
        ],
        recent_hard_inquiries_6m: 1,
        preferred_language: locale === 'hi' ? 'HI' : locale === 'hinglish' ? 'HINGLISH' : 'EN',
      });

      setLatencyMs(Math.round(performance.now() - start));
      setData(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const getZoneBadgeClass = (zone: string) => {
    switch (zone) {
      case 'GREEN_OPTIMAL':
        return 'zone-green';
      case 'AMBER_WARNING':
        return 'zone-amber';
      case 'RED_BREACH':
        return 'zone-red';
      default:
        return 'zone-green';
    }
  };

  return (
    <div className="twp-card">
      <div className="twp-card-header">
        <div>
          <h2 className="twp-card-title">
            <span>✨</span> Tab 4B: Fiduciary Spend & Earn Intelligence
          </h2>
          <div className="twp-card-subtitle">
            Section 5.2: 0% Commission • Deterministic Guardrails • 2,500ms Diagnostic SLA
          </div>
        </div>
        <button
          onClick={runAnalysis}
          disabled={loading}
          className="twp-btn twp-btn-primary"
        >
          {loading ? 'Running Orchestration...' : '⚡ Run Portfolio Diagnostic'}
        </button>
      </div>

      {error && (
        <div
          style={{
            padding: '12px',
            backgroundColor: 'var(--zone-red-bg)',
            color: 'var(--zone-red-text)',
            borderRadius: 'var(--radius-sm)',
            fontSize: '0.85rem',
            marginBottom: '14px',
          }}
        >
          {error}
        </div>
      )}

      {data && (() => {
        const analysis: any = data.analysis ?? data;
        const hygiene = analysis.credit_hygiene_audit;
        const midCycle = analysis.mid_cycle_prepayment_advice;
        const anchor = analysis.anchor_card_protection;
        const cardMix = analysis.recommended_card_mix;
        const redemption = analysis.redemption_wisdom;

        return (
        <div>
          {/* Header Summary & SLA Latency */}
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              backgroundColor: 'var(--twp-warm-ivory)',
              border: '1px solid var(--twp-border)',
              borderRadius: 'var(--radius-sm)',
              padding: '12px',
              marginBottom: '16px',
            }}
          >
            <div>
              <span style={{ fontSize: '0.85rem', fontWeight: 600 }}>
                {analysis.headline_summary}
              </span>
              <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
                Income Tier: {analysis.monthly_income_tier}
              </div>
            </div>

            {latencyMs !== null && (
              <span
                style={{
                  fontSize: '0.8rem',
                  fontWeight: 600,
                  padding: '4px 10px',
                  borderRadius: '4px',
                  backgroundColor: latencyMs <= 2500 ? 'var(--zone-green-bg)' : 'var(--zone-red-bg)',
                  color: latencyMs <= 2500 ? 'var(--zone-green-text)' : 'var(--zone-red-text)',
                }}
              >
                Diagnostic SLA: {latencyMs}ms {latencyMs <= 2500 ? '✓ PASS' : '⚠️ BREACH'}
              </span>
            )}
          </div>

          {/* Utilization & Credit Hygiene Grid */}
          <div className="grid-3" style={{ gap: '12px', marginBottom: '16px' }}>
            <div style={{ backgroundColor: 'var(--twp-soft-mint)', padding: '12px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--twp-border)' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>Aggregate Credit Limit</div>
              <div style={{ fontSize: '1.2rem', fontWeight: 700 }}>
                {formatInr(hygiene?.aggregate_credit_limit_inr ?? 0)}
              </div>
              <div style={{ fontSize: '0.7rem', color: 'var(--twp-muted-gray)' }}>
                Outstanding: {formatInr(hygiene?.aggregate_outstanding_inr ?? 0)}
              </div>
            </div>

            <div style={{ backgroundColor: 'var(--twp-soft-mint)', padding: '12px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--twp-border)' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>Credit Utilization</div>
              <div style={{ fontSize: '1.2rem', fontWeight: 700, display: 'flex', alignItems: 'center', gap: '8px' }}>
                <span>{hygiene?.utilization_pct}%</span>
                <span className={`zone-badge ${getZoneBadgeClass(hygiene?.utilization_zone)}`}>
                  {hygiene?.utilization_zone}
                </span>
              </div>
              <div style={{ fontSize: '0.7rem', color: 'var(--twp-muted-gray)' }}>
                Recommended Ceiling: &lt;= 30.00%
              </div>
            </div>

            <div style={{ backgroundColor: 'var(--twp-soft-mint)', padding: '12px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--twp-border)' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>Paydown to 30% Ceiling</div>
              <div style={{ fontSize: '1.2rem', fontWeight: 700, color: (hygiene?.paydown_for_30_pct_inr ?? 0) > 0 ? 'var(--zone-amber-text)' : 'var(--zone-green-text)' }}>
                {formatInr(hygiene?.paydown_for_30_pct_inr ?? 0)}
              </div>
              <div style={{ fontSize: '0.7rem', color: 'var(--twp-muted-gray)' }}>
                {(hygiene?.paydown_for_30_pct_inr ?? 0) > 0 ? 'Prepayment recommended' : 'Already in optimal zone'}
              </div>
            </div>
          </div>

          {/* Mid-Cycle Prepayment Advice & Anchor Card Protection */}
          {(midCycle || anchor) && (
            <div className="grid-2" style={{ gap: '12px', marginBottom: '16px' }}>
              {midCycle && (
                <div
                  style={{
                    backgroundColor: 'var(--zone-amber-bg)',
                    border: '1px solid var(--zone-amber-border)',
                    borderRadius: 'var(--radius-sm)',
                    padding: '12px',
                    fontSize: '0.8rem',
                    color: 'var(--zone-amber-text)',
                  }}
                >
                  <strong>⚡ Mid-Cycle Prepayment Advice:</strong>
                  <div style={{ marginTop: '4px' }}>
                    {typeof midCycle === 'object' ? midCycle.guidance : String(midCycle)}
                  </div>
                </div>
              )}

              {anchor && (
                <div
                  style={{
                    backgroundColor: 'var(--twp-soft-mint)',
                    border: '1px solid var(--twp-border)',
                    borderRadius: 'var(--radius-sm)',
                    padding: '12px',
                    fontSize: '0.8rem',
                    color: 'var(--twp-dark-slate)',
                  }}
                >
                  <strong>⚓ Anchor Card Protection:</strong>
                  <div style={{ marginTop: '4px' }}>
                    {typeof anchor === 'object' ? anchor.guidance : String(anchor)}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Recommended Card Mix */}
          <div style={{ marginBottom: '16px' }}>
            <h4 style={{ fontSize: '0.9rem', fontWeight: 700, marginBottom: '10px' }}>
              Recommended Card Mix (100% Unbiased Fiduciary Selection):
            </h4>

            {/* Mandatory RuPay UPI Card */}
            {cardMix?.mandatory_rupay_upi_card && (
              <div
                style={{
                  backgroundColor: 'var(--zone-green-bg)',
                  border: '1px solid var(--zone-green-border)',
                  borderRadius: 'var(--radius-sm)',
                  padding: '14px',
                  marginBottom: '10px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <span className="zone-badge zone-green" style={{ marginRight: '8px' }}>
                      Mandatory RuPay UPI Card
                    </span>
                    <strong>{cardMix.mandatory_rupay_upi_card.card_name}</strong> ({cardMix.mandatory_rupay_upi_card.bank_name || cardMix.mandatory_rupay_upi_card.issuer_bank})
                  </div>
                  <strong style={{ color: 'var(--zone-green-text)', fontSize: '0.95rem' }}>
                    +{formatInr(cardMix.mandatory_rupay_upi_card.projected_net_value_inr ?? cardMix.mandatory_rupay_upi_card.net_roi_inr ?? 0)}/yr
                  </strong>
                </div>
                <div style={{ fontSize: '0.8rem', marginTop: '6px', color: 'var(--zone-green-text)' }}>
                  {cardMix.mandatory_rupay_upi_card.why_recommended || cardMix.mandatory_rupay_upi_card.justification}
                </div>
              </div>
            )}

            {/* Core & Luxury Cards */}
            {cardMix?.core_and_luxury_cards?.map((card: any, idx: number) => (
              <div
                key={idx}
                style={{
                  backgroundColor: '#FFFFFF',
                  border: '1px solid var(--twp-border)',
                  borderRadius: 'var(--radius-sm)',
                  padding: '14px',
                  marginBottom: '8px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <span className="badge-tag" style={{ marginRight: '8px' }}>
                      {card.role || 'Core'}
                    </span>
                    <strong>{card.card_name}</strong> ({card.bank_name || card.issuer_bank})
                  </div>
                  <strong style={{ color: 'var(--twp-gold)', fontSize: '0.95rem' }}>
                    +{formatInr(card.projected_net_value_inr ?? card.net_roi_inr ?? 0)}/yr
                  </strong>
                </div>
                <div style={{ fontSize: '0.8rem', marginTop: '6px', color: 'var(--twp-dark-slate)' }}>
                  {card.why_recommended || card.justification}
                </div>
              </div>
            ))}
          </div>

          {/* Capitalization & Redemption Wisdom */}
          {redemption && (
            <div
              style={{
                backgroundColor: 'var(--twp-warm-ivory)',
                border: '1px solid var(--twp-border)',
                borderRadius: 'var(--radius-sm)',
                padding: '12px',
                fontSize: '0.8rem',
                lineHeight: 1.5,
              }}
            >
              <strong>💎 Redemption Wisdom:</strong>{' '}
              {typeof redemption === 'object' ? redemption.recommended_strategy : String(redemption)}
            </div>
          )}
        </div>
        );
      })()}
    </div>
  );
};
