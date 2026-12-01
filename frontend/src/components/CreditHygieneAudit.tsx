/**
 * The Wealth Project — Credit Hygiene & Anchor Card Audit Component
 * Parent Legal Entity: J Qube Innovations Private Limited
 * Module: Tab 4B Spend & Earn Intelligence (Sections 5.2, 6.1, 6.4, 9.1–9.4)
 */

import React from 'react';
import { CreditHygieneAuditData, MidCyclePrepaymentAdviceData, AnchorCardProtectionData, DevaluationAlertItem } from '../api/types';
import { formatInr } from '../utils/currencyFormatter';

export interface CreditHygieneAuditProps {
  hygiene: CreditHygieneAuditData;
  midCycleAdvice?: MidCyclePrepaymentAdviceData | string;
  anchorProtection?: AnchorCardProtectionData | string;
  onOpenMadCalculator?: () => void;
  devaluationAlerts?: DevaluationAlertItem[];
  isHindi?: boolean;
}

export const CreditHygieneAudit: React.FC<CreditHygieneAuditProps> = ({
  hygiene,
  midCycleAdvice,
  anchorProtection,
  onOpenMadCalculator,
  devaluationAlerts,
  isHindi = false,
}) => {
  const currentUtil = hygiene.combined_utilization_pct ?? hygiene.utilization_pct ?? 0.0;
  const totalLimit = hygiene.total_credit_limit_inr ?? hygiene.aggregate_credit_limit_inr ?? 0;
  const totalOutstanding = hygiene.total_outstanding_inr ?? hygiene.aggregate_outstanding_inr ?? 0;
  const paydown30 = hygiene.paydown_for_30_pct_inr ?? (totalLimit > 0 ? Math.max(0, totalOutstanding - 0.3 * totalLimit) : 0);
  const paydown50 = hygiene.paydown_for_50_pct_inr ?? (totalLimit > 0 ? Math.max(0, totalOutstanding - 0.5 * totalLimit) : 0);

  // Zone Tokens
  const getZoneMeta = (util: number) => {
    if (util <= 30.0) {
      return {
        zone: 'GREEN_OPTIMAL',
        text: '#0A382C',
        bg: '#DCFCE7',
        border: '#86EFAC',
        fillColor: '#16A34A',
        label: isHindi ? 'इष्टतम स्तर (≤ 30.00%)' : 'Optimal Target (≤ 30.00%)',
        desc: isHindi ? 'स्वस्थ स्कोर निर्माण व न्यूनतम जोखिम' : 'Healthy credit accretion & optimal bureau profile',
      };
    }
    if (util <= 50.0) {
      return {
        zone: 'AMBER_WARNING',
        text: '#B45309',
        bg: '#FEF3C7',
        border: '#FCD34D',
        fillColor: '#F59E0B',
        label: isHindi ? 'चेतावनी सीमा (30.01% - 50.00%)' : 'Warning Boundary (30.01% - 50.00%)',
        desc: isHindi ? '30% सीमा पार; प्री-पेमेंट अनुशंसित' : 'Breaching 30% advisory; paydown recommended',
      };
    }
    return {
      zone: 'RED_BREACH',
      text: '#B91C1C',
      bg: '#FEE2E2',
      border: '#FCA5A5',
      fillColor: '#DC2626',
      label: isHindi ? 'गंभीर सिबिल उल्लंघन (> 50.00%)' : 'Hard Bureau Ceiling Breach (> 50.00%)',
      desc: isHindi ? 'स्कोर में गिरावट का तत्काल जोखिम; तुरंत भुगतान करें' : 'High credit bureau penalty; immediate paydown needed',
    };
  };

  const zoneMeta = getZoneMeta(currentUtil);

  // Mid-Cycle Advice Parse
  const isPrepaymentTriggered = typeof midCycleAdvice === 'object' ? midCycleAdvice?.is_triggered : Boolean(midCycleAdvice);
  const prepaymentGuidance = typeof midCycleAdvice === 'object' ? midCycleAdvice?.guidance || midCycleAdvice?.advisory_message : String(midCycleAdvice || '');
  const prepaymentAmount = typeof midCycleAdvice === 'object' ? (midCycleAdvice?.prepayment_amount_inr ?? 0) : 0;
  const prepaymentDate = typeof midCycleAdvice === 'object' ? midCycleAdvice?.recommended_prepayment_date || `Cycle Day ${midCycleAdvice?.recommended_payment_day ?? 12}` : 'Cycle Day 12';

  // Anchor Card Protection Parse
  const oldestCardId = typeof anchorProtection === 'object' ? anchorProtection?.oldest_card_id : 'HDFC_REGALIA_GOLD';
  const anchorWarning = typeof anchorProtection === 'object'
    ? anchorProtection?.never_close_warning || anchorProtection?.guidance
    : String(anchorProtection || 'NEVER close this card. It anchors your average credit history length.');
  const openedDate = typeof anchorProtection === 'object' ? anchorProtection?.opened_month_year : 'April 2019';
  const activityReminder = typeof anchorProtection === 'object' && anchorProtection?.activity_reminder
    ? anchorProtection.activity_reminder
    : (isHindi
      ? 'सक्रियता अनुस्मारक: बैंक द्वारा निष्क्रियता के कारण कार्ड बंद होने से बचाने के लिए प्रत्येक 6 माह में कम से कम 1 छोटा ट्रांजेक्शन अवश्य करें।'
      : 'Activity Reminder: Charge at least one small recurring bill or merchant payment every 6 months to prevent bank-initiated dormancy or account closure.');

  // Default Devaluations if none passed
  const activeAlerts: DevaluationAlertItem[] = devaluationAlerts && devaluationAlerts.length > 0 ? devaluationAlerts : [
    {
      card_name: 'Axis Atlas / Magnus',
      severity: 'HIGH',
      summary: isHindi
        ? 'माइलस्टोन स्लैब व लाउंज रिवॉर्ड नियमों में हालिया कटौती लागू।'
        : 'Recent devaluation on milestone bonus tiers & airport lounge accessibility.',
      pivot_advice: isHindi
        ? 'पिवट सलाह: सामान्य किराना/दुकान खर्चों को कीवी रुपे यूपीआई (1.5%-5%) पर लाएं; प्रीमियम लग्जरी होटल/उड़ान ट्रांसफर हेतु एचडीएफसी इनफिनिया मेटल या एक्सिस एटलस प्राथमिकता दें।'
        : 'Fiduciary Pivot: Move everyday offline payments to Kiwi RuPay UPI (1.5%–5%); retain luxury travel points on HDFC Infinia Metal or Axis Atlas.',
    },
    {
      card_name: 'HDFC Regalia Gold',
      severity: 'MEDIUM',
      summary: isHindi
        ? 'घरेलू लाउंज एक्सेस के लिए ₹50,000 प्रति तिमाही न्यूनतम व्यय अनिवार्य।'
        : 'Domestic lounge access now requires ₹50,000 quarterly spend threshold.',
      pivot_advice: isHindi
        ? 'पिवट सलाह: लाउंज एक्सेस हेतु वैकल्पिक क्रेडिट कार्ड या रुपे यूपीआई लिंकेज का उपयोग करें।'
        : 'Fiduciary Pivot: Use zero-spend condition cards (e.g. ICICI Sapphiro alumni or Kiwi RuPay) for lounge access.',
    },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
      {/* 1. Active Devaluation Alert Callouts */}
      {activeAlerts.length > 0 && (
        <div
          style={{
            backgroundColor: '#FFFBEB',
            border: '1.5px solid #FCD34D',
            borderRadius: 'var(--radius-sm)',
            padding: '14px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
            <span style={{ fontSize: '1.25rem' }}>🚨</span>
            <strong style={{ fontSize: '0.9rem', color: '#92400E' }}>
              {isHindi ? 'सक्रिय क्रेडिट कार्ड अवमूल्यन चेतावनी व पिवट मार्गदर्शन:' : 'Active Credit Card Devaluation Alerts & Fiduciary Pivot Advisory:'}
            </strong>
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {activeAlerts.map((alert, idx) => (
              <div
                key={idx}
                style={{
                  backgroundColor: '#FFFFFF',
                  border: '1px solid #FDE68A',
                  borderRadius: '4px',
                  padding: '10px 12px',
                  fontSize: '0.8rem',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                  <strong style={{ color: '#92400E' }}>{alert.card_name}</strong>
                  <span
                    style={{
                      fontSize: '0.68rem',
                      fontWeight: 700,
                      padding: '2px 6px',
                      borderRadius: '4px',
                      backgroundColor: alert.severity === 'HIGH' ? '#FEE2E2' : '#FEF3C7',
                      color: alert.severity === 'HIGH' ? '#B91C1C' : '#B45309',
                      border: `1px solid ${alert.severity === 'HIGH' ? '#FCA5A5' : '#FCD34D'}`,
                    }}
                  >
                    {alert.severity} SEVERITY
                  </span>
                </div>
                <div style={{ color: '#78350F', marginBottom: '4px' }}>{alert.summary}</div>
                <div style={{ color: '#0A382C', fontWeight: 600 }}>💡 {alert.pivot_advice}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 2. Visual Utilization Gauge Header & Status */}
      <div
        style={{
          backgroundColor: '#FFFFFF',
          border: '1px solid var(--twp-border)',
          borderRadius: 'var(--radius-md)',
          padding: '18px',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '10px', marginBottom: '14px' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: 0, color: 'var(--twp-dark-slate)' }}>
                {isHindi ? 'क्रेडिट यूटिलाइज़ेशन व स्वच्छता ऑडिट' : 'Credit Hygiene & Utilization Gauge'}
              </h3>
              <span
                style={{
                  fontSize: '0.72rem',
                  fontWeight: 700,
                  padding: '3px 8px',
                  borderRadius: '4px',
                  backgroundColor: zoneMeta.bg,
                  color: zoneMeta.text,
                  border: `1px solid ${zoneMeta.border}`,
                }}
              >
                {zoneMeta.label}
              </span>
            </div>
            <p style={{ fontSize: '0.78rem', color: 'var(--twp-muted-gray)', margin: '4px 0 0 0' }}>
              {zoneMeta.desc}
            </p>
          </div>

          <div style={{ textAlign: 'right' }}>
            <div style={{ fontSize: '1.75rem', fontWeight: 800, color: zoneMeta.text, lineHeight: 1 }}>
              {currentUtil.toFixed(2)}%
            </div>
            <div style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)', marginTop: '2px' }}>
              {isHindi ? 'कुल सीमा उपयोग' : 'Combined Utilization'}
            </div>
          </div>
        </div>

        {/* The Horizontal Visual Gauge */}
        <div style={{ marginBottom: '8px' }}>
          {/* Gauge Track */}
          <div
            style={{
              position: 'relative',
              width: '100%',
              height: '24px',
              backgroundColor: '#F3F4F6',
              borderRadius: '12px',
              overflow: 'hidden',
              border: '1px solid #E5E7EB',
            }}
          >
            {/* 30% Target Marker Dotted Line */}
            <div
              style={{
                position: 'absolute',
                left: '30%',
                top: 0,
                bottom: 0,
                width: '2px',
                backgroundColor: '#166534',
                zIndex: 3,
                boxShadow: '0 0 4px rgba(22, 101, 52, 0.4)',
              }}
            />

            {/* 50% Hard Ceiling Marker Dotted Line */}
            <div
              style={{
                position: 'absolute',
                left: '50%',
                top: 0,
                bottom: 0,
                width: '2px',
                backgroundColor: '#DC2626',
                zIndex: 3,
                boxShadow: '0 0 4px rgba(220, 38, 38, 0.4)',
              }}
            />

            {/* Fill Bar */}
            <div
              style={{
                width: `${Math.min(100, Math.max(0, currentUtil))}%`,
                height: '100%',
                backgroundColor: zoneMeta.fillColor,
                borderRadius: '12px',
                transition: 'width 0.5s ease',
              }}
            />
          </div>

          {/* Marker Labels Below Track */}
          <div style={{ position: 'relative', width: '100%', height: '24px', marginTop: '4px' }}>
            {/* 0% Start */}
            <span style={{ position: 'absolute', left: '0%', fontSize: '0.68rem', color: 'var(--twp-muted-gray)' }}>
              0%
            </span>

            {/* 30% Marker Label */}
            <span
              style={{
                position: 'absolute',
                left: '30%',
                transform: 'translateX(-50%)',
                fontSize: '0.7rem',
                fontWeight: 700,
                color: '#166534',
                textAlign: 'center',
                whiteSpace: 'nowrap',
              }}
            >
              ▲ 30.0% ({isHindi ? 'टीडब्ल्यूपी लक्ष्य' : 'TWP Target'})
            </span>

            {/* 50% Marker Label */}
            <span
              style={{
                position: 'absolute',
                left: '50%',
                transform: 'translateX(-50%)',
                fontSize: '0.7rem',
                fontWeight: 700,
                color: '#DC2626',
                textAlign: 'center',
                whiteSpace: 'nowrap',
              }}
            >
              ▲ 50.0% ({isHindi ? 'सिबिल सीमा' : 'CIBIL Ceiling'})
            </span>

            {/* 100% End */}
            <span style={{ position: 'absolute', right: '0%', fontSize: '0.68rem', color: 'var(--twp-muted-gray)' }}>
              100%
            </span>
          </div>
        </div>

        {/* 3 Zone Tokens Legend Bar */}
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginTop: '4px', fontSize: '0.72rem' }}>
          <div
            style={{
              flex: 1,
              minWidth: '180px',
              padding: '6px 10px',
              borderRadius: '4px',
              backgroundColor: '#DCFCE7',
              color: '#0A382C',
              border: '1px solid #86EFAC',
              fontWeight: 600,
            }}
          >
            ● GREEN_OPTIMAL (≤ 30.00%): #0A382C on #DCFCE7
          </div>
          <div
            style={{
              flex: 1,
              minWidth: '180px',
              padding: '6px 10px',
              borderRadius: '4px',
              backgroundColor: '#FEF3C7',
              color: '#B45309',
              border: '1px solid #FCD34D',
              fontWeight: 600,
            }}
          >
            ● AMBER_WARNING (30.01%–50.00%): #B45309 on #FEF3C7
          </div>
          <div
            style={{
              flex: 1,
              minWidth: '180px',
              padding: '6px 10px',
              borderRadius: '4px',
              backgroundColor: '#FEE2E2',
              color: '#B91C1C',
              border: '1px solid #FCA5A5',
              fontWeight: 600,
            }}
          >
            ● RED_BREACH (&gt; 50.00%): #B91C1C on #FEE2E2
          </div>
        </div>
      </div>

      {/* 3. Limit, Outstanding & Paydown Metrics Grid */}
      <div className="grid-3" style={{ gap: '12px' }}>
        {/* Total Limit & Outstanding */}
        <div
          style={{
            backgroundColor: '#FFFFFF',
            border: '1px solid var(--twp-border)',
            padding: '14px',
            borderRadius: 'var(--radius-sm)',
          }}
        >
          <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
            {isHindi ? 'कुल क्रेडिट सीमा / वर्तमान बकाया' : 'Total Combined Limit / Outstanding'}
          </div>
          <div style={{ fontSize: '1.25rem', fontWeight: 800, marginTop: '4px', color: 'var(--twp-dark-slate)' }}>
            {formatInr(totalLimit)}
          </div>
          <div style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)', marginTop: '2px' }}>
            {isHindi ? 'वर्तमान बकाया:' : 'Current Outstanding:'}{' '}
            <strong style={{ color: zoneMeta.text }}>{formatInr(totalOutstanding)}</strong>
          </div>
        </div>

        {/* Exact Paydown to 30% Target */}
        <div
          style={{
            backgroundColor: paydown30 > 0 ? '#FEF3C7' : '#DCFCE7',
            border: `1px solid ${paydown30 > 0 ? '#FCD34D' : '#86EFAC'}`,
            padding: '14px',
            borderRadius: 'var(--radius-sm)',
          }}
        >
          <div style={{ fontSize: '0.75rem', color: paydown30 > 0 ? '#92400E' : '#0A382C', fontWeight: 600 }}>
            {isHindi ? '30% लक्ष्य प्राप्त करने हेतु आवश्यक भुगतान' : 'Paydown Required for 30.0% Target'}
          </div>
          <div style={{ fontSize: '1.25rem', fontWeight: 800, color: paydown30 > 0 ? '#B45309' : '#0A382C', marginTop: '4px' }}>
            {formatInr(paydown30)}
          </div>
          <div style={{ fontSize: '0.72rem', color: paydown30 > 0 ? '#78350F' : '#166534', marginTop: '2px' }}>
            {paydown30 > 0
              ? (isHindi ? 'ब्यूरो स्टेटमेंट जारी होने से पहले भुगतान करें' : 'Pay before statement cut to report sub-30%')
              : (isHindi ? 'उपयोगिता पहले से ही 30% के सुरक्षित दायरे में है' : 'Already inside TWP 30% optimal safe zone')}
          </div>
        </div>

        {/* Exact Paydown to 50% Ceiling */}
        <div
          style={{
            backgroundColor: paydown50 > 0 ? '#FEE2E2' : '#FFFFFF',
            border: `1px solid ${paydown50 > 0 ? '#FCA5A5' : 'var(--twp-border)'}`,
            padding: '14px',
            borderRadius: 'var(--radius-sm)',
          }}
        >
          <div style={{ fontSize: '0.75rem', color: paydown50 > 0 ? '#991B1B' : 'var(--twp-muted-gray)', fontWeight: 600 }}>
            {isHindi ? '50% सिबिल अधिकतम सीमा से नीचे आने हेतु भुगतान' : 'Paydown to Exit 50% Bureau Ceiling'}
          </div>
          <div style={{ fontSize: '1.25rem', fontWeight: 800, color: paydown50 > 0 ? '#B91C1C' : '#0A382C', marginTop: '4px' }}>
            {formatInr(paydown50)}
          </div>
          <div style={{ fontSize: '0.72rem', color: paydown50 > 0 ? '#7F1D1D' : 'var(--twp-muted-gray)', marginTop: '2px' }}>
            {paydown50 > 0
              ? (isHindi ? 'गंभीर सिबिल पेनाल्टी से बचाव हेतु तुरंत भुगतान करें' : 'Urgent: Avoid severe credit bureau score penalty')
              : (isHindi ? '50% की कठोर सीमा से पूर्णतः सुरक्षित' : 'Safely below 50% hard bureau penalty ceiling')}
          </div>
        </div>
      </div>

      {/* 4. Mid-Cycle Prepayment Advice & MAD Debt-Trap Launcher */}
      <div
        style={{
          backgroundColor: isPrepaymentTriggered ? '#FFFBEB' : '#F9FAFB',
          border: `1px solid ${isPrepaymentTriggered ? '#FCD34D' : '#E5E7EB'}`,
          borderRadius: 'var(--radius-sm)',
          padding: '14px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '12px',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: '10px', maxWidth: '680px' }}>
          <span style={{ fontSize: '1.35rem', lineHeight: 1 }}>⚡</span>
          <div>
            <strong style={{ fontSize: '0.85rem', color: '#92400E' }}>
              {isHindi ? 'मिड-साइकिल प्री-पेमेंट मार्गदर्शन:' : 'Mid-Cycle Prepayment Advisory (Cycle Day - 3 Days):'}
            </strong>
            <p style={{ fontSize: '0.78rem', color: '#78350F', margin: '4px 0 0 0', lineHeight: 1.45 }}>
              {prepaymentGuidance || (
                isHindi
                  ? `मासिक खर्च क्रेडिट सीमा के 30% से अधिक है। बिलिंग चक्र से 3 दिन पहले (${prepaymentDate}) ${formatInr(prepaymentAmount)} का भुगतान करें ताकि बैंक CIBIL को 30% से कम उपयोगिता रिपोर्ट करे।`
                  : `Monthly spend velocity exceeds 30% of combined limit. Prepay ${formatInr(prepaymentAmount)} on ${prepaymentDate} (3 days prior to statement cycle) to report sub-30% utilization to bureaus.`
              )}
            </p>
          </div>
        </div>

        {onOpenMadCalculator && (
          <button
            onClick={onOpenMadCalculator}
            className="twp-btn twp-btn-secondary"
            style={{
              borderColor: '#F59E0B',
              color: '#B45309',
              fontSize: '0.78rem',
              fontWeight: 600,
              padding: '6px 12px',
              whiteSpace: 'nowrap',
            }}
          >
            ⚠️ {isHindi ? 'MAD कर्ज-जाल कैलकुलेटर खोलें →' : 'Launch MAD Debt-Trap Calculator →'}
          </button>
        )}
      </div>

      {/* 5. Anchor Card Lock & 6-Month Activity Reminder */}
      <div
        style={{
          backgroundColor: '#F0FDF4',
          border: '1.5px solid #86EFAC',
          borderRadius: 'var(--radius-sm)',
          padding: '16px',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px', marginBottom: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span style={{ fontSize: '1.15rem' }}>⚓</span>
            <strong style={{ fontSize: '0.95rem', color: '#0A382C' }}>
              {isHindi ? 'एंकर कार्ड सुरक्षा — इसे कभी बंद न करें' : 'Anchor Card Lock — Do Not Close (can_close: false)'}
            </strong>
          </div>
          <span
            style={{
              fontSize: '0.72rem',
              fontWeight: 700,
              padding: '3px 8px',
              borderRadius: '4px',
              backgroundColor: '#0A382C',
              color: '#FFFFFF',
            }}
          >
            🔒 LOCKED • OLDEST TRADELINE
          </span>
        </div>

        <div style={{ fontSize: '0.85rem', fontWeight: 700, color: '#166534', marginBottom: '4px' }}>
          {oldestCardId} <span style={{ fontSize: '0.75rem', fontWeight: 500, color: 'var(--twp-muted-gray)' }}>({isHindi ? 'खाता आरंभ:' : 'Opened:'} {openedDate})</span>
        </div>

        <p style={{ fontSize: '0.78rem', color: '#14532D', margin: '0 0 8px 0', lineHeight: 1.45 }}>
          {anchorWarning}
        </p>

        {/* 6-Month Inactivity Reminder */}
        <div
          style={{
            backgroundColor: '#FFFFFF',
            border: '1px solid #BBF7D0',
            borderRadius: '4px',
            padding: '8px 12px',
            fontSize: '0.75rem',
            color: '#166534',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <span>⏰</span>
          <span><strong>{isHindi ? '6-माह सक्रियता नियम:' : '6-Month Activity Rule:'}</strong> {activityReminder}</span>
        </div>
      </div>
    </div>
  );
};
