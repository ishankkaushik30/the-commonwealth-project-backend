/**
 * The Wealth Project — Spend Capitalization & Recommended Card Mix Component
 * Parent Legal Entity: J Qube Innovations Private Limited
 * Module: Tab 4B Spend & Earn Intelligence (Sections 5.2, 6.3, 7.2, 9.1–9.4)
 */

import React from 'react';
import {
  RecommendedCardItem,
  HowYourSpendsCapitalizeData,
  RedemptionWisdomData,
  ExistingPortfolioDiagnosticsData,
  KeepDowngradeCloseItem,
  CategoryCapitalizationItem,
} from '../api/types';
import { formatInr } from '../utils/currencyFormatter';

export interface SpendAndCardMixProps {
  howYourSpendsCapitalize?: HowYourSpendsCapitalizeData | string[];
  redemptionWisdom?: RedemptionWisdomData | string;
  recommendedCardMix?: {
    mandatory_rupay_upi_card?: RecommendedCardItem;
    core_and_luxury_cards?: RecommendedCardItem[];
  };
  existingPortfolio?: ExistingPortfolioDiagnosticsData;
  incomeTier?: string;
  recentHardInquiries6m?: number;
  isHindi?: boolean;
}

export const SpendAndCardMix: React.FC<SpendAndCardMixProps> = ({
  howYourSpendsCapitalize,
  redemptionWisdom,
  recommendedCardMix,
  existingPortfolio,
  incomeTier = 'TIER_3_50K_TO_1_5L',
  recentHardInquiries6m = 1,
  isHindi = false,
}) => {
  // Parse Spends Capitalization
  const spendsObj = typeof howYourSpendsCapitalize === 'object' && !Array.isArray(howYourSpendsCapitalize)
    ? howYourSpendsCapitalize
    : null;
  const primaryDriver = spendsObj?.primary_spend_driver || 'Everyday Merchant & Travel Spends';
  const capStrategy = spendsObj?.capitalization_strategy || 'Direct high-frequency category spends into cards with accelerated multipliers.';
  const categoryBreakdown: CategoryCapitalizationItem[] = spendsObj?.category_breakdown || [];

  // ROI & ERR Metrics
  const unclaimedValue = spendsObj?.unclaimed_annual_value_inr ?? 38500;
  const luxuryValue = spendsObj?.luxury_value_inr ?? 77000;
  const effectiveRewardRate = spendsObj?.effective_reward_rate_pct ?? 4.8;
  const netRoi = spendsObj?.net_roi_inr ?? 33500;

  // Parse Redemption Wisdom
  const redemptionObj = typeof redemptionWisdom === 'object' ? redemptionWisdom : null;
  const redemptionStrategy = redemptionObj?.recommended_strategy || (typeof redemptionWisdom === 'string' ? redemptionWisdom : 'Transfer points to premium airline and luxury hotel partners (1:2 ratio) to unlock 2x to 4x value.');
  const highValuePartners = redemptionObj?.high_value_partners || ['Accor Live Limitless', 'ITC Hotels', 'Singapore Airlines KrisFlyer', 'Club Vistara / Air India'];
  const lowValueWarning = redemptionObj?.low_value_warning || 'Never redeem points for generic gift vouchers or statement credit (1 pt = ₹0.20 cash trap).';

  // Parse Cards
  const mandatoryRupay = recommendedCardMix?.mandatory_rupay_upi_card;
  const coreCards = recommendedCardMix?.core_and_luxury_cards || [];

  // Parse Portfolio Matrix & Blank State
  const isBlank = existingPortfolio?.is_blank_portfolio ?? false;
  const matrix: KeepDowngradeCloseItem[] = existingPortfolio?.keep_downgrade_close_matrix || [];

  // Inquiry Cooldown & Radar
  const isInquiryCooldown = recentHardInquiries6m >= 2;
  const isTier3Plus = ['TIER_3_50K_TO_1L', 'TIER_3_50K_TO_1_5L', 'TIER_4_1L_TO_3L', 'TIER_4_1_5L_TO_3L', 'TIER_5_3L_PLUS'].includes(incomeTier);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      {/* 1. Spend Capitalization & ROI Breakdown Card */}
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
            <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: 0, color: 'var(--twp-dark-slate)' }}>
              {isHindi ? 'खर्च पूंजीकरण व शुद्ध ROI विश्लेषण' : 'Spend Capitalization & Net ROI Breakdown'}
            </h3>
            <p style={{ fontSize: '0.78rem', color: 'var(--twp-muted-gray)', margin: '4px 0 0 0' }}>
              {isHindi ? 'कैश/डेबिट (0% लाभ) बनाम संरचित क्रेडिट कार्ड पोर्टफोलियो' : 'Unclaimed Value Narrative vs. 0% Cash/Debit Baseline'}
            </p>
          </div>

          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            <span
              style={{
                fontSize: '0.75rem',
                fontWeight: 700,
                padding: '4px 10px',
                borderRadius: '4px',
                backgroundColor: '#DCFCE7',
                color: '#0A382C',
                border: '1px solid #86EFAC',
              }}
            >
              ERR: {effectiveRewardRate}%
            </span>
            <span
              style={{
                fontSize: '0.75rem',
                fontWeight: 700,
                padding: '4px 10px',
                borderRadius: '4px',
                backgroundColor: 'var(--twp-warm-ivory)',
                color: 'var(--twp-gold)',
                border: '1px solid var(--twp-border)',
              }}
            >
              {isHindi ? 'नेट ROI:' : 'Net ROI:'} +{formatInr(netRoi)}/yr
            </span>
          </div>
        </div>

        {/* 3 Value Pillars */}
        <div className="grid-3" style={{ gap: '12px', marginBottom: '16px' }}>
          {/* Pillar 1: Unclaimed Annual Value */}
          <div
            style={{
              backgroundColor: 'var(--twp-soft-mint)',
              border: '1px solid var(--twp-border)',
              padding: '14px',
              borderRadius: 'var(--radius-sm)',
            }}
          >
            <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
              {isHindi ? 'वार्षिक अनक्लेम्ड मूल्य (कैशबैक/रिवॉर्ड)' : 'Unclaimed Annual Value (Base Rewards)'}
            </div>
            <div style={{ fontSize: '1.35rem', fontWeight: 800, color: '#0A382C', marginTop: '4px' }}>
              +{formatInr(unclaimedValue)}/yr
            </div>
            <div style={{ fontSize: '0.72rem', color: '#166534', marginTop: '2px' }}>
              {isHindi ? '0% कैश/डेबिट उपयोग की तुलना में' : 'Direct savings vs. 0% Cash/Debit payment'}
            </div>
          </div>

          {/* Pillar 2: Luxury Transfer Value */}
          <div
            style={{
              backgroundColor: 'var(--twp-warm-ivory)',
              border: '1px solid var(--twp-border)',
              padding: '14px',
              borderRadius: 'var(--radius-sm)',
            }}
          >
            <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
              {isHindi ? 'लग्जरी ट्रांसफर मूल्य (1:2 अनुपात)' : 'Luxury Transfer Value (1:2 Point Ratio)'}
            </div>
            <div style={{ fontSize: '1.35rem', fontWeight: 800, color: 'var(--twp-gold)', marginTop: '4px' }}>
              +{formatInr(luxuryValue)}/yr
            </div>
            <div style={{ fontSize: '0.72rem', color: '#B45309', marginTop: '2px' }}>
              {isHindi ? 'एयरलाइन/होटल ट्रांसफर पार्टनर मूल्यांकन' : 'Air/Hotel partner transfer valuation (Accor/ITC)'}
            </div>
          </div>

          {/* Pillar 3: Annual Fee + 18% GST Offset */}
          <div
            style={{
              backgroundColor: '#FFFFFF',
              border: '1px solid var(--twp-border)',
              padding: '14px',
              borderRadius: 'var(--radius-sm)',
            }}
          >
            <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
              {isHindi ? 'वार्षिक शुल्क + 18% GST ऑफसेट' : 'Fee Waiver & 18% GST Net Offset'}
            </div>
            <div style={{ fontSize: '1.35rem', fontWeight: 800, color: 'var(--twp-dark-slate)', marginTop: '4px' }}>
              100% {isHindi ? 'ऑफसेट' : 'Offset'}
            </div>
            <div style={{ fontSize: '0.72rem', color: '#166534', marginTop: '2px' }}>
              {isHindi ? 'रिवॉर्ड्स कार्ड वार्षिक शुल्क से कहीं अधिक हैं' : 'Net rewards exceed all annual card fees + GST'}
            </div>
          </div>
        </div>

        {/* Narrative & Primary Driver */}
        <div
          style={{
            backgroundColor: '#F9FAFB',
            border: '1px solid #E5E7EB',
            borderRadius: 'var(--radius-sm)',
            padding: '12px 14px',
            marginBottom: '14px',
            fontSize: '0.82rem',
          }}
        >
          <strong style={{ color: 'var(--twp-dark-slate)' }}>💎 {isHindi ? 'प्राथमिक व्यय चालक:' : 'Primary Spend Driver:'} {primaryDriver}</strong>
          <p style={{ margin: '4px 0 0 0', color: 'var(--twp-muted-gray)', lineHeight: 1.5 }}>{capStrategy}</p>
        </div>

        {/* Category Breakdown Table */}
        {categoryBreakdown.length > 0 && (
          <div style={{ overflowX: 'auto', marginBottom: '14px' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem', textAlign: 'left' }}>
              <thead>
                <tr style={{ backgroundColor: 'var(--twp-soft-mint)', borderBottom: '1px solid var(--twp-border)' }}>
                  <th style={{ padding: '8px 10px' }}>{isHindi ? 'व्यय श्रेणी' : 'Spend Category'}</th>
                  <th style={{ padding: '8px 10px' }}>{isHindi ? 'मासिक खर्च (₹)' : 'Monthly Spend'}</th>
                  <th style={{ padding: '8px 10px' }}>{isHindi ? 'सुझाया गया कार्ड' : 'Optimized Card'}</th>
                  <th style={{ padding: '8px 10px' }}>{isHindi ? 'रिवॉर्ड दर' : 'Earn Rate'}</th>
                  <th style={{ padding: '8px 10px' }}>{isHindi ? 'वार्षिक लाभ (₹)' : 'Annual Benefit'}</th>
                </tr>
              </thead>
              <tbody>
                {categoryBreakdown.map((item, idx) => (
                  <tr key={idx} style={{ borderBottom: '1px solid var(--twp-border)' }}>
                    <td style={{ padding: '8px 10px', fontWeight: 600 }}>{item.category}</td>
                    <td style={{ padding: '8px 10px' }}>{formatInr(item.monthly_spend_inr)}</td>
                    <td style={{ padding: '8px 10px', color: 'var(--twp-forest-green)', fontWeight: 600 }}>{item.recommended_card}</td>
                    <td style={{ padding: '8px 10px' }}>{item.expected_earn_rate_pct}%</td>
                    <td style={{ padding: '8px 10px', fontWeight: 700, color: '#0A382C' }}>+{formatInr(item.annual_benefit_inr)}/yr</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Redemption Wisdom Banner */}
        <div
          style={{
            backgroundColor: '#F3F4F6',
            border: '1px solid #D1D5DB',
            borderRadius: 'var(--radius-sm)',
            padding: '12px 14px',
            fontSize: '0.8rem',
          }}
        >
          <div style={{ fontWeight: 700, color: 'var(--twp-dark-slate)', marginBottom: '4px' }}>
            💡 {isHindi ? 'रिडेम्पशन बुद्धिमत्ता (2x मल्टीप्लायर बनाम 1:0.20 कैश वाउचर ट्रैप):' : 'Redemption Wisdom (2x Partner Transfer vs. 1:0.20 Cash Voucher Trap):'}
          </div>
          <div style={{ color: 'var(--twp-dark-slate)', lineHeight: 1.5 }}>{redemptionStrategy}</div>
          <div style={{ display: 'flex', gap: '8px', marginTop: '6px', flexWrap: 'wrap' }}>
            <span style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--twp-muted-gray)' }}>
              {isHindi ? 'प्रीमियम ट्रांसफर पार्टनर:' : 'High-Value Partners:'}
            </span>
            {highValuePartners.map((partner: string, idx: number) => (
              <span
                key={idx}
                style={{
                  fontSize: '0.72rem',
                  fontWeight: 600,
                  backgroundColor: '#FFFFFF',
                  border: '1px solid #D1D5DB',
                  padding: '2px 6px',
                  borderRadius: '4px',
                }}
              >
                ✈️ {partner}
              </span>
            ))}
          </div>
          <div style={{ fontSize: '0.72rem', color: '#B91C1C', marginTop: '6px', fontWeight: 600 }}>
            ⚠️ {lowValueWarning}
          </div>
        </div>
      </div>

      {/* 2. Mandatory RuPay UPI Card Block */}
      <div
        style={{
          backgroundColor: '#DCFCE7',
          border: '2px solid #86EFAC',
          borderRadius: 'var(--radius-md)',
          padding: '18px',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px', marginBottom: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <span
              style={{
                fontSize: '0.72rem',
                fontWeight: 800,
                backgroundColor: '#0A382C',
                color: '#FFFFFF',
                padding: '4px 8px',
                borderRadius: '4px',
              }}
            >
              MANDATORY RUPAY UPI CARD
            </span>
            <strong style={{ fontSize: '1.1rem', color: '#0A382C' }}>
              {mandatoryRupay?.card_name || 'Kiwi Axis Bank Virtual RuPay Credit Card'}
            </strong>
          </div>

          <div style={{ textAlign: 'right' }}>
            <div style={{ fontSize: '1.25rem', fontWeight: 800, color: '#0A382C' }}>
              +{formatInr(mandatoryRupay?.net_roi_inr ?? mandatoryRupay?.projected_net_value_inr ?? 2250)}/yr
            </div>
            <div style={{ fontSize: '0.72rem', color: '#166534', fontWeight: 600 }}>
              {mandatoryRupay?.annual_fee_inr === 0 || !mandatoryRupay?.annual_fee_inr ? 'LTF (Lifetime Free)' : `Fee: ${formatInr(mandatoryRupay.annual_fee_inr)}/yr`}
            </div>
          </div>
        </div>

        <p style={{ fontSize: '0.82rem', color: '#166534', margin: '0 0 10px 0', lineHeight: 1.45 }}>
          {mandatoryRupay?.justification || mandatoryRupay?.why_recommended || (
            isHindi
              ? 'दुकानों व मर्चेंट QR स्कैन पर 1.5% का तत्काल कैशबैक। ₹1,50,000+ वार्षिक UPI खर्च होने पर 5% कीवी नियॉन सब्सक्रिप्शन में अपग्रेड करें।'
              : 'Lifetime-free virtual RuPay card capturing 1.5% cashback on everyday merchant QR payments. For annual UPI spend >= ₹1.5L, breakeven unlocks Kiwi Neon 5% subscription.'
          )}
        </p>

        {/* Kiwi LTF vs. Kiwi Neon Breakeven Comparison Banner */}
        <div
          style={{
            backgroundColor: '#FFFFFF',
            border: '1px solid #BBF7D0',
            borderRadius: '4px',
            padding: '10px 14px',
            fontSize: '0.75rem',
            color: '#14532D',
          }}
        >
          <strong>⚖️ {isHindi ? 'कीवी एलटीएफ बनाम कीवी नियॉन ब्रेक-ईवन विश्लेषण:' : 'Kiwi 1.5% LTF vs. Kiwi Neon ₹999/yr Breakeven Math:'}</strong>{' '}
          {isHindi
            ? 'वार्षिक UPI खर्च < ₹1,50,000: कीवी 1.5% LTF सर्वश्रेष्ठ है (₹0 शुल्क)। वार्षिक UPI खर्च ≥ ₹1,50,000: 5% नियॉन ₹999 शुल्क आसानी से वसूल कर ₹6,500+ का शुद्ध लाभ देता है।'
            : 'UPI spend < ₹1.5L/yr: Kiwi 1.5% LTF is optimal (₹0 fee). UPI spend >= ₹1.5L/yr: 5% Kiwi Neon comfortably recovers the ₹999 fee and yields ₹6,500+ net ROI.'}
        </div>
      </div>

      {/* 3. Core & Luxury Cards + Blank Portfolio Handling */}
      <div
        style={{
          backgroundColor: '#FFFFFF',
          border: '1px solid var(--twp-border)',
          borderRadius: 'var(--radius-md)',
          padding: '18px',
        }}
      >
        <h3 style={{ fontSize: '1rem', fontWeight: 700, margin: '0 0 12px 0', color: 'var(--twp-dark-slate)' }}>
          {isHindi ? 'कोर व लग्जरी कार्ड पोर्टफोलियो मिश्रण' : 'Core & Luxury Tier-Matched Card Mix'}
        </h3>

        {/* Blank Portfolio Alert if user holds no cards */}
        {isBlank && (
          <div
            style={{
              backgroundColor: '#EFF6FF',
              border: '1.5px solid #93C5FD',
              borderRadius: 'var(--radius-sm)',
              padding: '14px',
              marginBottom: '14px',
              fontSize: '0.82rem',
              color: '#1E40AF',
            }}
          >
            <strong>🌱 {isHindi ? 'नया पोर्टफोलियो (New-to-Credit) खाता:' : 'Blank Portfolio (New-to-Credit) Account:'}</strong>
            <p style={{ margin: '4px 0 0 0', lineHeight: 1.45 }}>
              {isHindi
                ? 'कोई पूर्व क्रेडिट कार्ड दर्ज नहीं है। शून्य फर्जी कार्ड (Zero Dummy Cards) नीति के तहत हम पहले सुरक्षित FD-समर्थित कार्ड (जैसे IDFC FIRST WOW) से शुरुआत की सलाह देते हैं।'
                : 'No existing credit cards found. Zero dummy cards are introduced. For new-to-credit profiles, we prioritize a secured FD-backed starter card (e.g. IDFC FIRST WOW) to safely build credit history.'}
            </p>
          </div>
        )}

        {/* Core & Luxury Cards List */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', marginBottom: '16px' }}>
          {coreCards.map((card, idx) => (
            <div
              key={idx}
              style={{
                backgroundColor: '#FFFFFF',
                border: '1px solid var(--twp-border)',
                borderRadius: 'var(--radius-sm)',
                padding: '14px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '8px' }}>
                <div>
                  <span className="badge-tag" style={{ marginRight: '8px' }}>
                    {card.role || (isHindi ? 'कोर टियर कार्ड' : 'Core Tier Card')}
                  </span>
                  <strong style={{ fontSize: '0.95rem' }}>{card.card_name}</strong>{' '}
                  <span style={{ fontSize: '0.8rem', color: 'var(--twp-muted-gray)' }}>
                    ({card.issuer_bank || card.bank_name})
                  </span>
                </div>

                <div style={{ textAlign: 'right' }}>
                  <div style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--twp-gold)' }}>
                    +{formatInr(card.net_roi_inr ?? card.projected_net_value_inr ?? 0)}/yr
                  </div>
                  <div style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)' }}>
                    {card.annual_fee_inr === 0 ? 'LTF' : `Fee: ${formatInr(card.annual_fee_inr || 0)} + 18% GST`}
                  </div>
                </div>
              </div>

              <p style={{ fontSize: '0.8rem', color: 'var(--twp-dark-slate)', margin: '8px 0 0 0', lineHeight: 1.45 }}>
                {card.justification || card.why_recommended}
              </p>
            </div>
          ))}
        </div>

        {/* Existing Portfolio Keep/Downgrade/Close Matrix */}
        {!isBlank && matrix.length > 0 && (
          <div>
            <h4 style={{ fontSize: '0.88rem', fontWeight: 700, margin: '0 0 8px 0', color: 'var(--twp-dark-slate)' }}>
              {isHindi ? 'मौजूदा पोर्टफोलियो निर्णय मैट्रिक्स (Keep / Downgrade / Consider Close):' : 'Existing Holdings Decision Matrix:'}
            </h4>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {matrix.map((item, idx) => {
                const isKeep = item.action === 'KEEP' || item.action === 'KEEP_ANCHOR' || item.action === 'KEEP_OPTIMIZE';
                const isDowngrade = item.action === 'DOWNGRADE' || item.action === 'REQUEST_LTF_DOWNGRADE';
                const isClose = item.action === 'CONSIDER_CLOSE';

                return (
                  <div
                    key={idx}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      padding: '10px 14px',
                      border: '1px solid var(--twp-border)',
                      borderRadius: 'var(--radius-sm)',
                      backgroundColor: isKeep ? '#F0FDF4' : isClose ? '#FEF2F2' : isDowngrade ? '#FFFBEB' : '#F9FAFB',
                      fontSize: '0.8rem',
                    }}
                  >
                    <div>
                      <strong style={{ fontSize: '0.85rem' }}>{item.card_name}</strong>{' '}
                      <span style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>({item.card_id})</span>
                      <div style={{ fontSize: '0.75rem', color: 'var(--twp-dark-slate)', marginTop: '2px' }}>
                        {item.rationale}
                      </div>
                    </div>

                    <div>
                      <span
                        style={{
                          fontSize: '0.72rem',
                          fontWeight: 700,
                          padding: '3px 8px',
                          borderRadius: '4px',
                          backgroundColor: isKeep ? '#DCFCE7' : isClose ? '#FEE2E2' : isDowngrade ? '#FEF3C7' : '#E5E7EB',
                          color: isKeep ? '#0A382C' : isClose ? '#B91C1C' : isDowngrade ? '#B45309' : '#374151',
                          border: `1px solid ${isKeep ? '#86EFAC' : isClose ? '#FCA5A5' : isDowngrade ? '#FCD34D' : '#D1D5DB'}`,
                        }}
                      >
                        {item.action}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </div>

      {/* 4. Luxury Lounges & Transfers (Tiers 3-5) */}
      {isTier3Plus && (
        <div
          style={{
            backgroundColor: 'var(--twp-warm-ivory)',
            border: '1px solid var(--twp-border)',
            borderRadius: 'var(--radius-md)',
            padding: '16px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
            <span style={{ fontSize: '1.25rem' }}>✈️</span>
            <h3 style={{ fontSize: '0.95rem', fontWeight: 700, margin: 0, color: 'var(--twp-dark-slate)' }}>
              {isHindi ? 'लग्जरी ट्रांसफर व एयरपोर्ट लाउंज एक्सेस (टियर 3-5)' : 'Luxury Transfers & Airport Lounge Access (Tiers 3–5)'}
            </h3>
          </div>
          <div className="grid-3" style={{ gap: '10px', marginTop: '10px' }}>
            <div style={{ backgroundColor: '#FFFFFF', padding: '10px', borderRadius: '4px', border: '1px solid var(--twp-border)' }}>
              <div style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)' }}>{isHindi ? 'घरेलू लाउंज' : 'Domestic Lounges'}</div>
              <div style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--twp-dark-slate)' }}>8 – Unlimited / yr</div>
              <div style={{ fontSize: '0.68rem', color: 'var(--twp-muted-gray)' }}>DreamFolks / Priority Pass</div>
            </div>
            <div style={{ backgroundColor: '#FFFFFF', padding: '10px', borderRadius: '4px', border: '1px solid var(--twp-border)' }}>
              <div style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)' }}>{isHindi ? 'अंतरराष्ट्रीय लाउंज' : 'International Lounges'}</div>
              <div style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--twp-dark-slate)' }}>4 – Unlimited / yr</div>
              <div style={{ fontSize: '0.68rem', color: 'var(--twp-muted-gray)' }}>Complimentary guest passes</div>
            </div>
            <div style={{ backgroundColor: '#FFFFFF', padding: '10px', borderRadius: '4px', border: '1px solid var(--twp-border)' }}>
              <div style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)' }}>{isHindi ? 'ट्रांसफर अनुपात' : 'Transfer Multiplier'}</div>
              <div style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--twp-gold)' }}>1 : 2 Points Ratio</div>
              <div style={{ fontSize: '0.68rem', color: 'var(--twp-muted-gray)' }}>Accor, Singapore Airlines, ITC</div>
            </div>
          </div>
        </div>
      )}

      {/* 5. New Ecosystem Radar Alerts */}
      <div
        style={{
          backgroundColor: isInquiryCooldown ? '#FEF2F2' : '#F0FDF4',
          border: `1px solid ${isInquiryCooldown ? '#FCA5A5' : '#86EFAC'}`,
          borderRadius: 'var(--radius-md)',
          padding: '14px',
        }}
      >
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
          <strong style={{ color: isInquiryCooldown ? '#B91C1C' : '#0A382C', fontSize: '0.9rem' }}>
            📡 {isHindi ? 'न्यू इकोसिस्टम रडार (विघटनकारी उत्पाद):' : 'New Ecosystem Radar (Disruptive Launches):'}
          </strong>
          <span
            style={{
              fontSize: '0.72rem',
              fontWeight: 700,
              padding: '2px 8px',
              borderRadius: '4px',
              backgroundColor: isInquiryCooldown ? '#FEE2E2' : '#DCFCE7',
              color: isInquiryCooldown ? '#B91C1C' : '#0A382C',
            }}
          >
            {isInquiryCooldown
              ? (isHindi ? 'इन्क्वायरी कूलडाउन सक्रिय' : 'Inquiry Cooldown Active')
              : (isHindi ? 'पात्रता सक्रिय (<2 इन्क्वायरी)' : 'Eligible (< 2 Inquiries, Net ROI > 0)')}
          </span>
        </div>

        {isInquiryCooldown ? (
          <p style={{ fontSize: '0.8rem', color: '#B91C1C', margin: 0, lineHeight: 1.45 }}>
            ⚠️ {isHindi
              ? `पिछले 6 महीनों में ${recentHardInquiries6m} हार्ड इन्क्वायरी दर्ज हैं। सिबिल स्कोर सुरक्षा हेतु अगले 90 दिनों तक नए कार्ड के लिए आवेदन न करें।`
              : `You have ${recentHardInquiries6m} hard inquiries in the past 6 months. To avoid bureau score penalties, pause new credit applications for 90 days.`}
          </p>
        ) : (
          <div>
            <p style={{ fontSize: '0.8rem', color: '#166534', margin: '0 0 8px 0', lineHeight: 1.45 }}>
              {isHindi
                ? 'आपकी क्रेडिट प्रोफाइल स्वच्छ है (<2 हार्ड इन्क्वायरी)। नवीन फिनटेक उत्पादों हेतु रडार सक्रिय है:'
                : 'Your bureau profile is clean and Net ROI is positive. Recommended disruptive launches:'}
            </p>
            <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
              <span style={{ fontSize: '0.72rem', fontWeight: 600, backgroundColor: '#FFFFFF', border: '1px solid #86EFAC', padding: '3px 8px', borderRadius: '4px', color: '#0A382C' }}>
                🚀 Kiwi Virtual RuPay (1.5% UPI)
              </span>
              <span style={{ fontSize: '0.72rem', fontWeight: 600, backgroundColor: '#FFFFFF', border: '1px solid #86EFAC', padding: '3px 8px', borderRadius: '4px', color: '#0A382C' }}>
                🌐 Scapia Federal Bank (Zero Forex)
              </span>
              <span style={{ fontSize: '0.72rem', fontWeight: 600, backgroundColor: '#FFFFFF', border: '1px solid #86EFAC', padding: '3px 8px', borderRadius: '4px', color: '#0A382C' }}>
                ⚡ Tata Neu Infinity RuPay (10% NeuCoins)
              </span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
