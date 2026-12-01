/**
 * The Wealth Project — MAD (Minimum Amount Due) Debt-Trap Calculator Sandbox
 * Parent Legal Entity: J Qube Innovations Private Limited
 * Endpoint: POST /api/v1/credit-cards/calculators/mad-trap
 * Section 6.2: Quantitative breakdown of 42% APR revolving interest + 18% GST compounding trap
 */

import React, { useState, useEffect } from 'react';
import { apiClient } from '../api/client';
import { MadDebtTrapResponse } from '../api/types';
import { formatInr } from '../utils/currencyFormatter';
import { useApp } from '../context/AppContext';

export const MadTrapCalculator: React.FC = () => {
  const { locale } = useApp();
  const [statementBalance, setStatementBalance] = useState<number>(50000);
  const [aprPct, setAprPct] = useState<number>(42.0);
  const [monthlyMadPct, setMonthlyMadPct] = useState<number>(5.0);
  const [result, setResult] = useState<MadDebtTrapResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const calculateMadTrap = async (bal = statementBalance, apr = aprPct, mad = monthlyMadPct) => {
    try {
      setLoading(true);
      setError(null);
      const cleanBal = typeof bal === 'number' && !isNaN(bal) ? bal : 50000;
      const cleanApr = typeof apr === 'number' && !isNaN(apr) ? apr : 42.0;
      const cleanMad = typeof mad === 'number' && !isNaN(mad) && mad > 0 ? mad : 5.0;
      const res = await apiClient.calculateMadTrap({
        statement_balance_inr: cleanBal,
        apr_pct: cleanApr,
        monthly_mad_pct: cleanMad,
      });
      setResult(res);
    } catch (err: any) {
      setError(err.message || 'Failed to calculate MAD debt-trap simulation');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    calculateMadTrap(statementBalance, aprPct, monthlyMadPct);
  }, []);

  const handleApplyPreset = (bal: number, apr: number) => {
    setStatementBalance(bal);
    setAprPct(apr);
    calculateMadTrap(bal, apr, monthlyMadPct);
  };

  const isHindi = locale === 'hi';

  return (
    <div className="twp-card" style={{ border: '2px solid var(--zone-red-border)' }}>
      {/* Card Header & Presets */}
      <div className="twp-card-header">
        <div>
          <h2 className="twp-card-title">
            <span style={{ color: 'var(--zone-red-text)' }}>⚠️</span>{' '}
            {isHindi ? 'मिनिमम अमाउंट ड्यू (MAD) कर्ज-जाल कैलकुलेटर' : 'MAD (Minimum Amount Due) Debt-Trap Calculator'}
          </h2>
          <div className="twp-card-subtitle">
            {isHindi
              ? 'धारा 6.2: 42% वार्षिक ब्याज (APR) और 18% GST का चक्रवृद्धि नुकसान'
              : 'Section 6.2: 42% APR compounding interest + 18% GST revolving debt-trap breakdown'}
          </div>
        </div>

        {/* Quick Presets */}
        <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
          <button
            onClick={() => handleApplyPreset(50000, 42.0)}
            className="twp-btn twp-btn-secondary"
            style={{ fontSize: '0.72rem', padding: '4px 8px' }}
          >
            {isHindi ? '₹50,000 @ 42%' : '₹50k @ 42% APR'}
          </button>
          <button
            onClick={() => handleApplyPreset(150000, 36.0)}
            className="twp-btn twp-btn-secondary"
            style={{ fontSize: '0.72rem', padding: '4px 8px' }}
          >
            {isHindi ? '₹1,50,000 @ 36%' : '₹1.5L @ 36% APR'}
          </button>
          <button
            onClick={() => handleApplyPreset(25000, 42.0)}
            className="twp-btn twp-btn-secondary"
            style={{ fontSize: '0.72rem', padding: '4px 8px' }}
          >
            {isHindi ? '₹25,000 @ 42%' : '₹25k @ 42% APR'}
          </button>
        </div>
      </div>

      {/* Input Parameters */}
      <div className="grid-3" style={{ marginBottom: '16px' }}>
        <div className="form-group">
          <label className="form-label">
            {isHindi ? 'स्टेटमेंट कुल बकाया (INR)' : 'Statement Balance (INR)'}
          </label>
          <input
            type="number"
            value={statementBalance}
            onChange={(e) => setStatementBalance(Number(e.target.value))}
            className="form-input"
            min={1000}
            step={5000}
          />
        </div>

        <div className="form-group">
          <label className="form-label">
            {isHindi ? 'वार्षिक ब्याज दर / APR (%)' : 'Annual APR (%)'}
          </label>
          <input
            type="number"
            value={aprPct}
            onChange={(e) => setAprPct(Number(e.target.value))}
            className="form-input"
            min={12}
            max={48}
            step={0.5}
          />
        </div>

        <div className="form-group">
          <label className="form-label">
            {isHindi ? 'न्यूनतम देय राशि / MAD % (मानक: 5%)' : 'Monthly MAD % (Standard: 5%)'}
          </label>
          <input
            type="number"
            value={isNaN(monthlyMadPct) ? '' : monthlyMadPct}
            onChange={(e) => {
              const val = e.target.value === '' ? 5 : parseFloat(e.target.value);
              setMonthlyMadPct(isNaN(val) ? 5 : val);
            }}
            className="form-input"
            min={1}
            max={50}
            step={0.5}
          />
        </div>
      </div>

      <div style={{ marginBottom: '16px' }}>
        <button
          onClick={() => calculateMadTrap(statementBalance, aprPct, monthlyMadPct)}
          disabled={loading}
          className="twp-btn twp-btn-primary"
          style={{ width: '100%', backgroundColor: 'var(--zone-red-text)', fontWeight: 600 }}
        >
          {loading
            ? (isHindi ? 'चक्रवृद्धि ब्याज की गणना हो रही है...' : 'Calculating Compounding Math...')
            : `${isHindi ? 'कर्ज-जाल की गणना करें:' : 'Dissect Debt-Trap for'} ${formatInr(statementBalance)} @ ${aprPct}% APR (${monthlyMadPct}% MAD)`}
        </button>
      </div>

      {/* Error State */}
      {error && (
        <div
          style={{
            padding: '12px',
            backgroundColor: 'var(--zone-red-bg)',
            border: '1px solid var(--zone-red-border)',
            color: 'var(--zone-red-text)',
            borderRadius: 'var(--radius-sm)',
            fontSize: '0.85rem',
            marginBottom: '16px',
          }}
        >
          {error}
        </div>
      )}

      {/* Results Presentation */}
      {result && (
        <div
          style={{
            backgroundColor: 'var(--zone-red-bg)',
            border: '1px solid var(--zone-red-border)',
            borderRadius: 'var(--radius-md)',
            padding: '18px',
          }}
        >
          {/* Header Badge */}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px', flexWrap: 'wrap', gap: '8px' }}>
            <span style={{ fontWeight: 700, color: 'var(--zone-red-text)', fontSize: '0.95rem' }}>
              🚨 {isHindi ? 'गंभीर वित्तीय नुकसान चेतावनी' : 'Severe Mathematical Compounding Alert'}
            </span>
            <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
              <span className="zone-badge zone-red" style={{ fontSize: '0.8rem' }}>
                {result.months_to_clear >= 60
                  ? (isHindi ? '60+ महीने (5+ वर्ष से अधिक)' : '60+ Months (Display Capped at 5 Years)')
                  : `${result.months_to_clear} ${isHindi ? 'महीने' : 'Months'}`}
              </span>
              {result.is_display_capped && (
                <span className="badge-tag" style={{ fontSize: '0.72rem' }}>
                  {isHindi ? '60-माह सीमा लागू' : '60-Month Cap Reached'}
                </span>
              )}
            </div>
          </div>

          {/* Core Metrics Grid */}
          <div className="grid-3" style={{ gap: '12px', marginBottom: '16px' }}>
            {/* 1. If Paying MAD */}
            <div style={{ backgroundColor: '#FFFFFF', padding: '14px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--zone-red-border)' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
                {isHindi ? `MAD (${result.monthly_mad_pct ?? monthlyMadPct}%) चुकाने पर कुल नकद भुगतान` : `Total Cash Paid (Under ${result.monthly_mad_pct ?? monthlyMadPct}% MAD)`}
              </div>
              <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--zone-red-text)', marginTop: '2px' }}>
                {formatInr(result.total_cash_paid_inr)}
              </div>
              <div style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)', marginTop: '2px' }}>
                {isHindi ? 'मूल स्टेटमेंट राशि:' : 'on initial'} {formatInr(result.statement_balance_inr)} {isHindi ? 'पर' : 'balance'}
              </div>
            </div>

            {/* 2. Total Interest & 18% GST Lost */}
            <div style={{ backgroundColor: '#FFFFFF', padding: '14px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--zone-red-border)' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
                {isHindi ? 'कुल ब्याज + 18% GST नुकसान' : 'Total Interest + 18% GST Lost'}
              </div>
              <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--zone-red-text)', marginTop: '2px' }}>
                {formatInr(result.total_interest_and_gst_lost_inr)}
              </div>
              <div style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)', marginTop: '2px' }}>
                {formatInr(result.total_interest_inr)} Int + {formatInr(result.total_gst_inr)} GST
              </div>
            </div>

            {/* 3. If Paid 100% TAD */}
            <div style={{ backgroundColor: '#FFFFFF', padding: '14px', borderRadius: 'var(--radius-sm)', border: '1px solid var(--zone-green-border)' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
                {isHindi ? '100% TAD चुकाने पर ब्याज लागत' : 'TAD Interest Cost (100% on time)'}
              </div>
              <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--zone-green-text)', marginTop: '2px' }}>
                ₹0
              </div>
              <div style={{ fontSize: '0.72rem', color: 'var(--zone-green-text)', marginTop: '2px', fontWeight: 600 }}>
                {isHindi ? 'बचत:' : 'Pure Savings:'} {formatInr(result.total_interest_and_gst_lost_inr)}
              </div>
            </div>
          </div>

          {/* Comparison / Cost Multiplier */}
          <div
            style={{
              backgroundColor: '#FFFFFF',
              border: '1px solid var(--zone-red-border)',
              borderRadius: 'var(--radius-sm)',
              padding: '12px 14px',
              fontSize: '0.825rem',
              color: 'var(--zone-red-text)',
              marginBottom: '12px',
            }}
          >
            <strong>
              {isHindi ? 'लागत तुलना:' : 'Extra Cost Comparison vs. TAD:'}{' '}
            </strong>
            {result.cost_multiplier_vs_tad ? (
              <span>
                {isHindi
                  ? `MAD चुकाने पर आप मूल खरीद का ${result.cost_multiplier_vs_tad} गुना चुकाते हैं!`
                  : `By paying only MAD, you pay ${result.cost_multiplier_vs_tad}x of the original purchase amount in finance charges!`}
              </span>
            ) : (
              <span>
                {isHindi
                  ? `MAD चुकाने पर आप ₹${formatInr(result.total_interest_and_gst_lost_inr)} अतिरिक्त ब्याज व कर गंवाते हैं!`
                  : `By paying only MAD, you waste ${formatInr(result.total_interest_and_gst_lost_inr)} on revolving finance charges!`}
              </span>
            )}
            {result.remaining_balance_at_cap_inr > 0 && (
              <div style={{ marginTop: '4px', fontSize: '0.75rem', color: '#991B1B' }}>
                {isHindi
                  ? `* 60 महीनों के बाद भी ₹${formatInr(result.remaining_balance_at_cap_inr)} मूल बकाया शेष रह जाता है!`
                  : `* Even after 60 monthly payments, a lingering balance of ${formatInr(result.remaining_balance_at_cap_inr)} remains unpaid!`}
              </div>
            )}
          </div>

          {/* Fiduciary Advice */}
          <div style={{ fontSize: '0.78rem', color: '#7F1D1D', lineHeight: 1.5 }}>
            <strong>{isHindi ? 'The Wealth Project निष्पक्ष सलाह:' : 'The Wealth Project Fiduciary Advice:'}</strong>{' '}
            {isHindi
              ? 'क्रेडिट कार्ड पर कभी भी केवल मिनिमम ड्यू (MAD) न चुकाएं। बैंक पहले दिन से 42% का चक्रवृद्धि ब्याज वसूलते हैं और सभी ब्याज पर 18% GST लगता है। हमेशा नियत तारीख से पहले 100% कुल देय राशि (TAD) चुकाएं।'
              : 'Never revolve credit card balances by paying only Minimum Amount Due (MAD). Banks levy ~42% APR compounding interest starting from transaction dates, plus 18% GST on all finance charges. Always pay 100% Total Amount Due (TAD) on time.'}
          </div>
        </div>
      )}
    </div>
  );
};
