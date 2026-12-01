/**
 * The Wealth Project — 30% / 50% Utilization, Prepayment & Card Closure Boundary Tester
 * Parent Legal Entity: J Qube Innovations Private Limited
 * Verifies TC-CC-002 (Utilization Boundary & Prepayment) & TC-CC-009 (Card Closure Guardrails)
 * Sections 6.1 & 6.4 of LLD
 */

import React, { useState, useEffect } from 'react';
import { apiClient } from '../api/client';
import { formatInr } from '../utils/currencyFormatter';
import { useApp } from '../context/AppContext';

export const UtilizationBoundaryLab: React.FC = () => {
  const { locale } = useApp();
  const isHindi = locale === 'hi';

  // 1. Combined Utilization Inputs
  const [totalLimit, setTotalLimit] = useState<number>(300000);
  const [totalOutstanding, setTotalOutstanding] = useState<number>(85000);
  const [monthlySpend, setMonthlySpend] = useState<number>(100000);
  const [billingCycleDay, setBillingCycleDay] = useState<number>(15);

  // 2. Card Closure Simulator Inputs
  const [cardToCloseLimit, setCardToCloseLimit] = useState<number>(100000);
  const [isAnchorOldest, setIsAnchorOldest] = useState<boolean>(false);
  const [selectedCardId, setSelectedCardId] = useState<string>('HDFC_MILLENNIA');

  // Backend response state
  const [utilizationData, setUtilizationData] = useState<any>(null);
  const [closureData, setClosureData] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [closureLoading, setClosureLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Real-time calculation fallbacks
  const computedUtilPct = totalLimit > 0 ? Number(((totalOutstanding / totalLimit) * 100).toFixed(2)) : 0;
  const paydown30 = Math.max(0, Math.round(totalOutstanding - 0.30 * totalLimit));
  const paydown50 = Math.max(0, Math.round(totalOutstanding - 0.50 * totalLimit));

  const getZone = (pct: number) => {
    if (pct <= 30.00) return 'GREEN_OPTIMAL';
    if (pct <= 50.00) return 'AMBER_WARNING';
    return 'RED_BREACH';
  };

  const activeZone = getZone(computedUtilPct);

  // Fetch backend verification
  const syncUtilizationWithBackend = async (
    limit = totalLimit,
    outstanding = totalOutstanding,
    spend = monthlySpend,
    cycleDay = billingCycleDay
  ) => {
    try {
      setLoading(true);
      setError(null);
      const res = await apiClient.evaluateUtilization({
        cards: [
          { card_id: 'PRIMARY_CARD', credit_limit: limit, current_outstanding: outstanding }
        ],
        monthly_spend_inr: spend,
        billing_cycle_day: cycleDay,
      });
      setUtilizationData(res);
    } catch (err: any) {
      setError(err.message || 'Failed to sync with utilization engine');
    } finally {
      setLoading(false);
    }
  };

  const evaluateClosure = async () => {
    try {
      setClosureLoading(true);
      const remainingLimit = totalLimit - cardToCloseLimit;
      const res = await apiClient.evaluateCardClosure({
        card_id: selectedCardId,
        cards: [
          { card_id: selectedCardId, credit_limit: cardToCloseLimit, current_outstanding: 0 },
          { card_id: 'OTHER_CARDS', credit_limit: Math.max(1, remainingLimit), current_outstanding: totalOutstanding }
        ],
        oldest_card_id: isAnchorOldest ? selectedCardId : 'DIFFERENT_CARD'
      });
      setClosureData(res);
    } catch (err: any) {
      console.error(err);
    } finally {
      setClosureLoading(false);
    }
  };

  useEffect(() => {
    syncUtilizationWithBackend(totalLimit, totalOutstanding, monthlySpend, billingCycleDay);
    evaluateClosure();
  }, [totalLimit, totalOutstanding, monthlySpend, billingCycleDay, cardToCloseLimit, isAnchorOldest]);

  // One-click boundary preset handlers
  const handleBoundaryPreset = (percentage: number) => {
    const newOutstanding = Math.round((percentage / 100) * totalLimit);
    setTotalOutstanding(newOutstanding);
    syncUtilizationWithBackend(totalLimit, newOutstanding, monthlySpend, billingCycleDay);
  };

  // Prepayment advice logic (Section 6.1)
  const isPrepaymentRequired = monthlySpend > 0.30 * totalLimit;
  const prepaymentAmount = isPrepaymentRequired ? Math.round(monthlySpend - 0.30 * totalLimit) : 0;
  const recommendedPrepayDay = billingCycleDay > 3 ? billingCycleDay - 3 : 28;

  // Post-closure local metrics
  const postCloseLimit = totalLimit - cardToCloseLimit;
  const postCloseUtilPct = postCloseLimit > 0 ? Number(((totalOutstanding / postCloseLimit) * 100).toFixed(2)) : 999;
  const isClosureRejected = isAnchorOldest || postCloseLimit <= 0 || postCloseUtilPct > 50.00;

  return (
    <div className="twp-card" style={{ border: '2px solid var(--twp-border-dark)' }}>
      {/* Header */}
      <div className="twp-card-header">
        <div>
          <h2 className="twp-card-title">
            <span>🧪</span>{' '}
            {isHindi
              ? '30% / 50% क्रेडिट यूटिलाइज़ेशन व कार्ड क्लोज़र लैब'
              : '30% / 50% Utilization, Prepayment & Safe-Closure Lab'}
          </h2>
          <div className="twp-card-subtitle">
            {isHindi
              ? 'TC-CC-002 (30%/50% सीमाएं व प्रीपेमेंट) और TC-CC-009 (एंकर कार्ड सुरक्षा) टेस्ट हार्नेस'
              : 'TC-CC-002 (Boundary & Prepayment) and TC-CC-009 (Anchor Oldest Card Protection) Test Sandbox'}
          </div>
        </div>

        {/* Boundary Presets */}
        <div style={{ display: 'flex', gap: '6px', alignItems: 'center', flexWrap: 'wrap' }}>
          {utilizationData?.status === 'SUCCESS' && (
            <span className="badge-tag" style={{ fontSize: '0.7rem', backgroundColor: 'var(--twp-soft-mint)', color: 'var(--zone-green-text)' }}>
              ✓ Engine Verified
            </span>
          )}
          {loading && (
            <span style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)' }}>Computing...</span>
          )}
          <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--twp-muted-gray)' }}>
            {isHindi ? 'सीमा प्रीसेट्स:' : 'Boundary Presets:'}
          </span>
          <button
            onClick={() => handleBoundaryPreset(30.00)}
            className="twp-btn twp-btn-secondary"
            style={{ fontSize: '0.72rem', padding: '3px 8px', color: 'var(--zone-green-text)', borderColor: 'var(--zone-green-border)' }}
          >
            30.00% (Green)
          </button>
          <button
            onClick={() => handleBoundaryPreset(30.01)}
            className="twp-btn twp-btn-secondary"
            style={{ fontSize: '0.72rem', padding: '3px 8px', color: 'var(--zone-amber-text)', borderColor: 'var(--zone-amber-border)' }}
          >
            30.01% (Amber)
          </button>
          <button
            onClick={() => handleBoundaryPreset(50.00)}
            className="twp-btn twp-btn-secondary"
            style={{ fontSize: '0.72rem', padding: '3px 8px', color: 'var(--zone-amber-text)', borderColor: 'var(--zone-amber-border)' }}
          >
            50.00% (Amber)
          </button>
          <button
            onClick={() => handleBoundaryPreset(50.01)}
            className="twp-btn twp-btn-secondary"
            style={{ fontSize: '0.72rem', padding: '3px 8px', color: 'var(--zone-red-text)', borderColor: 'var(--zone-red-border)' }}
          >
            50.01% (Red)
          </button>
        </div>
      </div>

      {error && (
        <div
          style={{
            padding: '10px 14px',
            backgroundColor: 'var(--zone-red-bg)',
            color: 'var(--zone-red-text)',
            borderRadius: 'var(--radius-sm)',
            fontSize: '0.825rem',
            marginBottom: '14px',
          }}
        >
          {error}
        </div>
      )}

      {/* Part 1: Utilization Inputs Grid */}
      <div className="grid-2" style={{ gap: '14px', marginBottom: '16px' }}>
        <div className="form-group">
          <label className="form-label">
            {isHindi ? 'कुल क्रेडिट कार्ड लिमिट (L_total)' : 'Combined Credit Limit (L_total in ₹)'}
          </label>
          <input
            type="number"
            value={totalLimit}
            onChange={(e) => setTotalLimit(Number(e.target.value))}
            className="form-input"
            step={25000}
            min={10000}
          />
        </div>

        <div className="form-group">
          <label className="form-label">
            {isHindi ? 'वर्तमान कुल बकाया (B_total)' : 'Current Outstanding Balance (B_total in ₹)'}
          </label>
          <input
            type="number"
            value={totalOutstanding}
            onChange={(e) => setTotalOutstanding(Number(e.target.value))}
            className="form-input"
            step={5000}
            min={0}
          />
        </div>

        <div className="form-group">
          <label className="form-label">
            {isHindi ? 'अनुमानित मासिक खर्च (S_month)' : 'Estimated Monthly Spend (S_month in ₹)'}
          </label>
          <input
            type="number"
            value={monthlySpend}
            onChange={(e) => setMonthlySpend(Number(e.target.value))}
            className="form-input"
            step={5000}
            min={0}
          />
        </div>

        <div className="form-group">
          <label className="form-label">
            {isHindi ? 'बिलिंग साइकल तारीख (1–31)' : 'Billing Cycle Statement Day (1–31)'}
          </label>
          <input
            type="number"
            value={billingCycleDay}
            onChange={(e) => setBillingCycleDay(Number(e.target.value))}
            className="form-input"
            min={1}
            max={31}
          />
        </div>
      </div>

      {/* Utilization Zone Diagnostic Panel */}
      <div
        style={{
          padding: '16px',
          borderRadius: 'var(--radius-md)',
          backgroundColor:
            activeZone === 'GREEN_OPTIMAL'
              ? 'var(--zone-green-bg)'
              : activeZone === 'AMBER_WARNING'
              ? 'var(--zone-amber-bg)'
              : 'var(--zone-red-bg)',
          border: `1px solid ${
            activeZone === 'GREEN_OPTIMAL'
              ? 'var(--zone-green-border)'
              : activeZone === 'AMBER_WARNING'
              ? 'var(--zone-amber-border)'
              : 'var(--zone-red-border)'
          }`,
          marginBottom: '20px',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px', flexWrap: 'wrap', gap: '8px' }}>
          <div>
            <span
              style={{
                fontSize: '1.25rem',
                fontWeight: 800,
                color:
                  activeZone === 'GREEN_OPTIMAL'
                    ? 'var(--zone-green-text)'
                    : activeZone === 'AMBER_WARNING'
                    ? 'var(--zone-amber-text)'
                    : 'var(--zone-red-text)',
              }}
            >
              {computedUtilPct}% Utilization
            </span>
            <span style={{ marginLeft: '10px' }} className={`zone-badge zone-${activeZone === 'GREEN_OPTIMAL' ? 'green' : activeZone === 'AMBER_WARNING' ? 'amber' : 'red'}`}>
              {activeZone}
            </span>
          </div>

          <div style={{ fontSize: '0.75rem', fontWeight: 600 }}>
            {activeZone === 'GREEN_OPTIMAL' && (
              <span style={{ color: 'var(--zone-green-text)' }}>
                {isHindi ? '✓ 30.00% की सुरक्षित सीमा के अंदर (उत्कृष्ट CIBIL स्कोर)' : '✓ Within <= 30.00% The Wealth Project Recommendation'}
              </span>
            )}
            {activeZone === 'AMBER_WARNING' && (
              <span style={{ color: 'var(--zone-amber-text)' }}>
                {isHindi ? '⚠️ चेतावनी: 30.01% - 50.00% (स्कोर पर नकारात्मक प्रभाव)' : '⚠️ Warning: 30.01% - 50.00% Bureau Ceiling Zone'}
              </span>
            )}
            {activeZone === 'RED_BREACH' && (
              <span style={{ color: 'var(--zone-red-text)' }}>
                {isHindi ? '🚨 50.00% की सीमा पार! क्रेडिट स्कोर में भारी गिरावट का खतरा' : '🚨 Hard Breach: > 50.00% Bureau Ceiling Exceeded'}
              </span>
            )}
          </div>
        </div>

        {/* Paydown Required Metrics */}
        <div className="grid-3" style={{ gap: '10px', marginTop: '12px' }}>
          <div style={{ backgroundColor: '#FFFFFF', padding: '12px', borderRadius: 'var(--radius-sm)' }}>
            <div style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)' }}>
              {isHindi ? '30% सीमा तक पहुंचने के लिए पेडाउन' : 'Paydown Needed for 30% Target'}
            </div>
            <div style={{ fontSize: '1.15rem', fontWeight: 700, color: paydown30 > 0 ? 'var(--zone-amber-text)' : 'var(--zone-green-text)' }}>
              {paydown30 > 0 ? formatInr(paydown30) : '₹0 (Optimal)'}
            </div>
            <div style={{ fontSize: '0.7rem', color: 'var(--twp-muted-gray)' }}>
              Target ceiling: {formatInr(0.30 * totalLimit)}
            </div>
          </div>

          <div style={{ backgroundColor: '#FFFFFF', padding: '12px', borderRadius: 'var(--radius-sm)' }}>
            <div style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)' }}>
              {isHindi ? '50% ब्यूरो सीमा तक पहुंचने के लिए पेडाउन' : 'Paydown Needed for 50% Bureau Cap'}
            </div>
            <div style={{ fontSize: '1.15rem', fontWeight: 700, color: paydown50 > 0 ? 'var(--zone-red-text)' : 'var(--zone-green-text)' }}>
              {paydown50 > 0 ? formatInr(paydown50) : '₹0 (Below 50%)'}
            </div>
            <div style={{ fontSize: '0.7rem', color: 'var(--twp-muted-gray)' }}>
              Hard maximum: {formatInr(0.50 * totalLimit)}
            </div>
          </div>

          <div style={{ backgroundColor: '#FFFFFF', padding: '12px', borderRadius: 'var(--radius-sm)' }}>
            <div style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)' }}>
              {isHindi ? 'मिड-साइकल प्रीपेमेंट स्थिति' : 'Mid-Cycle Prepayment Advice'}
            </div>
            <div style={{ fontSize: '1.15rem', fontWeight: 700, color: isPrepaymentRequired ? 'var(--zone-amber-text)' : 'var(--zone-green-text)' }}>
              {isPrepaymentRequired ? formatInr(prepaymentAmount) : (isHindi ? 'आवश्यक नहीं' : 'Not Required')}
            </div>
            <div style={{ fontSize: '0.7rem', color: 'var(--twp-muted-gray)' }}>
              {isPrepaymentRequired
                ? (isHindi ? `${recommendedPrepayDay} तारीख को प्रीपे करें` : `Pay 3 days prior on Day ${recommendedPrepayDay}`)
                : (isHindi ? 'खर्च 30% से कम' : 'Monthly spend <= 30%')}
            </div>
          </div>
        </div>

        {/* Prepayment Detailed Directive */}
        {isPrepaymentRequired && (
          <div
            style={{
              marginTop: '12px',
              backgroundColor: '#FFFFFF',
              border: '1px solid var(--zone-amber-border)',
              borderRadius: 'var(--radius-sm)',
              padding: '10px 14px',
              fontSize: '0.8rem',
              color: 'var(--zone-amber-text)',
            }}
          >
            <strong>⚡ {isHindi ? 'मिड-साइकल प्रीपेमेंट निर्देश:' : 'Mid-Cycle Prepayment Directive:'}</strong>{' '}
            {isHindi
              ? `आपका मासिक खर्च (${formatInr(monthlySpend)}) कुल लिमिट के 30% (${formatInr(0.30 * totalLimit)}) से अधिक है। ब्यूरो को उच्च उपयोगिता रिपोर्ट होने से रोकने के लिए बिलिंग तारीख (${billingCycleDay}) से 3 दिन पहले तारीख ${recommendedPrepayDay} को ${formatInr(prepaymentAmount)} का भुगतान करें।`
              : `Your monthly spends (${formatInr(monthlySpend)}) exceed 30% of aggregate limit (${formatInr(0.30 * totalLimit)}). Make an interim pre-payment of ${formatInr(prepaymentAmount)} on Day ${recommendedPrepayDay} (3 days before statement date ${billingCycleDay}) so only optimal <= 30% balances are reported to CIBIL.`}
          </div>
        )}
      </div>

      {/* Part 2: Card Closure Simulator (TC-CC-009) */}
      <div
        style={{
          borderTop: '1px solid var(--twp-border)',
          paddingTop: '18px',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px', flexWrap: 'wrap', gap: '8px' }}>
          <div>
            <h3 style={{ fontSize: '0.95rem', fontWeight: 700 }}>
              🛡️ {isHindi ? 'कार्ड क्लोज़र सिम्युलेटर (TC-CC-009)' : 'Card Closure Simulator (TC-CC-009)'}
            </h3>
            <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
              {isHindi
                ? 'जांचें कि किसी कार्ड को बंद करने से एंकर एज नष्ट होगी या यूटिलाइज़ेशन 50% से ऊपर उछलेगा'
                : 'Evaluate post-closure utilization impact and anchor oldest card lifespan protection'}
            </div>
          </div>

          <span
            className={`zone-badge ${isClosureRejected ? 'zone-red' : postCloseUtilPct > 30 ? 'zone-amber' : 'zone-green'}`}
            style={{ fontSize: '0.78rem' }}
          >
            {isClosureRejected
              ? (isHindi ? '❌ कार्ड बंद करना प्रतिबंधित' : '❌ CLOSURE REJECTED')
              : postCloseUtilPct > 30
              ? (isHindi ? '⚠️ चेतावनी के साथ अनुमति' : '⚠️ CAN CLOSE WITH ADVISORY')
              : (isHindi ? '✓ सुरक्षित रूप से बंद कर सकते हैं' : '✓ SAFE TO CLOSE')}
          </span>
        </div>

        {/* Closure Controls */}
        <div className="grid-3" style={{ gap: '12px', marginBottom: '14px' }}>
          <div className="form-group">
            <label className="form-label">{isHindi ? 'बंद करने हेतु कार्ड आईडी' : 'Card ID to Close'}</label>
            <input
              type="text"
              value={selectedCardId}
              onChange={(e) => setSelectedCardId(e.target.value)}
              className="form-input"
            />
          </div>

          <div className="form-group">
            <label className="form-label">{isHindi ? 'इस कार्ड की लिमिट (L_k)' : 'Card Credit Limit (L_k in ₹)'}</label>
            <input
              type="number"
              value={cardToCloseLimit}
              onChange={(e) => setCardToCloseLimit(Number(e.target.value))}
              className="form-input"
              step={10000}
              min={1000}
            />
          </div>

          <div style={{ display: 'flex', alignItems: 'center', paddingTop: '20px' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer', fontSize: '0.8rem' }}>
              <input
                type="checkbox"
                checked={isAnchorOldest}
                onChange={(e) => setIsAnchorOldest(e.target.checked)}
                style={{ width: '16px', height: '16px' }}
              />
              <span style={{ fontWeight: 600, color: isAnchorOldest ? 'var(--zone-red-text)' : 'var(--twp-dark-slate)' }}>
                {isHindi ? 'यह मेरा सबसे पुराना (एंकर) कार्ड है' : 'This is my Oldest (Anchor) Card'}
              </span>
            </label>
          </div>
        </div>

        {/* Post-Closure Impact Box */}
        <div
          style={{
            backgroundColor: isClosureRejected ? 'var(--zone-red-bg)' : 'var(--twp-soft-mint)',
            border: `1px solid ${isClosureRejected ? 'var(--zone-red-border)' : 'var(--twp-border)'}`,
            borderRadius: 'var(--radius-sm)',
            padding: '14px',
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px', marginBottom: '8px' }}>
            <div style={{ fontSize: '0.825rem' }}>
              <strong>{isHindi ? 'कार्ड बंद करने के बाद कुल लिमिट:' : 'Post-Closure Remaining Limit:'}</strong>{' '}
              {formatInr(Math.max(0, postCloseLimit))} (घटी: {formatInr(cardToCloseLimit)})
            </div>
            <div style={{ fontSize: '0.825rem' }}>
              <strong>{isHindi ? 'पोस्ट-क्लोज़र यूटिलाइज़ेशन:' : 'Post-Closure Utilization:'}</strong>{' '}
              <span style={{ fontWeight: 700, color: postCloseUtilPct > 50 ? 'var(--zone-red-text)' : postCloseUtilPct > 30 ? 'var(--zone-amber-text)' : 'var(--zone-green-text)' }}>
                {postCloseUtilPct}%
              </span>
            </div>
          </div>

          {/* Statutory Reason if Rejected */}
          {isClosureRejected ? (
            <div style={{ fontSize: '0.78rem', color: 'var(--zone-red-text)', lineHeight: 1.5 }}>
              <strong>{isHindi ? 'अस्वीकृति कारण (TC-CC-009):' : 'Rejection Reason (TC-CC-009):'}</strong>{' '}
              {isAnchorOldest
                ? (isHindi
                  ? 'यह आपका सबसे पुराना कार्ड है जो क्रेडिट इतिहास की अवधि को संभालता है। इसे बंद करने से क्रेडिट एज समाप्त हो जाएगी और स्कोर गिर जाएगा!'
                  : 'Anchor Card Protection: This card anchors your credit history length. Closing your oldest credit tradeline destroys credit age and degrades bureau scoring!')
                : postCloseUtilPct > 50.00
                ? (isHindi
                  ? `इस कार्ड को बंद करने से आपकी यूटिलाइज़ेशन ${postCloseUtilPct}% हो जाएगी जो कि 50% की अधिकतम कानूनी सीमा से अधिक है!`
                  : `Closing this card compresses your remaining credit limit, catapulting utilization to ${postCloseUtilPct}% (> 50.00% bureau ceiling breach)!`)
                : (isHindi
                  ? 'शेष लिमिट शून्य या उससे कम नहीं हो सकती!'
                  : 'Remaining credit limit must be greater than zero!')}
            </div>
          ) : (
            <div style={{ fontSize: '0.78rem', color: 'var(--zone-green-text)', lineHeight: 1.5 }}>
              ✓ {isHindi
                ? `यह कार्ड सुरक्षित रूप से बंद किया जा सकता है। पोस्ट-क्लोज़र उपयोगिता (${postCloseUtilPct}%) 50% की ब्यूरो सीमा के अंदर है और यह एंकर कार्ड नहीं है।`
                : `Safe to close: This card is not your oldest anchor card and remaining utilization (${postCloseUtilPct}%) remains within credit safety boundaries.`}
              {postCloseUtilPct > 30 && (
                <div style={{ color: 'var(--zone-amber-text)', marginTop: '4px' }}>
                  {isHindi
                    ? `⚠️ सलाह: बंद करने के बाद यूटिलाइज़ेशन 30% से अधिक (${postCloseUtilPct}%) होगी। 30% लक्ष्य पर लौटने के लिए ${formatInr(Math.max(0, Math.round(totalOutstanding - 0.30 * postCloseLimit)))} का पेडाउन करें।`
                    : `⚠️ Advisory: Post-closure utilization exceeds 30%. Consider paying down ${formatInr(Math.max(0, Math.round(totalOutstanding - 0.30 * postCloseLimit)))} to return to optimal green zone.`}
                </div>
              )}
            </div>
          )}

          {closureLoading && (
            <div style={{ marginTop: '8px', fontSize: '0.72rem', color: 'var(--twp-muted-gray)' }}>
              Evaluating card closure engine...
            </div>
          )}

          {closureData?.analysis?.advisory_message && (
            <div style={{ marginTop: '8px', fontSize: '0.74rem', color: 'var(--twp-muted-gray)', borderTop: '1px dashed rgba(0,0,0,0.1)', paddingTop: '6px' }}>
              Engine Feedback: {closureData.analysis.advisory_message}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
