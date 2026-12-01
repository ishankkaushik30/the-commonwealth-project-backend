/**
 * The Wealth Project — Card Discovery, Blank Portfolio & Annual Spend Sync Form
 * Parent Legal Entity: J Qube Innovations Private Limited
 * Endpoint: POST /api/v1/credit-cards/holdings
 * Sections 5.2, 7.3 & 10.1 of LLD
 */

import React, { useState, useEffect } from 'react';
import { apiClient } from '../api/client';
import { CardCatalogItem } from '../api/types';
import { formatInr } from '../utils/currencyFormatter';
import { useApp } from '../context/AppContext';

export interface AnnualSpendCategories {
  upi_daily: number;
  online_shopping: number;
  utilities_bills: number;
  groceries_dining: number;
  travel_flights_hotels: number;
  forex_international: number;
  tax_insurance_other: number;
}

export interface UserHoldingsCard {
  card_id: string;
  card_name?: string;
  credit_limit_inr: number;
  current_outstanding_inr: number;
  billing_cycle_day: number;
  opened_month_year: string;
  actual_annual_fee_inr: number;
  is_anchor_oldest: boolean;
}

export const HoldingsSpendForm: React.FC = () => {
  const { locale, mode } = useApp();
  const isHindi = locale === 'hi';

  // 1. Blank Portfolio Toggle
  const [hasNoCreditCards, setHasNoCreditCards] = useState<boolean>(false);

  // 2. Existing Cards List
  const [cards, setCards] = useState<UserHoldingsCard[]>([
    {
      card_id: 'HDFC_REGALIA_GOLD',
      card_name: 'HDFC Regalia Gold',
      credit_limit_inr: 300000,
      current_outstanding_inr: 45000,
      billing_cycle_day: 15,
      opened_month_year: '2020-03',
      actual_annual_fee_inr: 2500,
      is_anchor_oldest: true,
    },
  ]);

  // 3. Annual Spend Inputs
  const [annualSpends, setAnnualSpends] = useState<AnnualSpendCategories>({
    upi_daily: 180000,
    online_shopping: 150000,
    utilities_bills: 96000,
    groceries_dining: 180000,
    travel_flights_hotels: 240000,
    forex_international: 50000,
    tax_insurance_other: 60000,
  });

  // 4. Catalog Autocomplete Lookup
  const [catalogQuery, setCatalogQuery] = useState<string>('');
  const [catalogSuggestions, setCatalogSuggestions] = useState<CardCatalogItem[]>([]);
  const [showSuggestions, setShowSuggestions] = useState<boolean>(false);

  // 5. Statutory Platform / Consent Flags
  const [isIosDevice, setIsIosDevice] = useState<boolean>(false);
  const [smsConsentGranted, setSmsConsentGranted] = useState<boolean>(false);

  const [loading, setLoading] = useState<boolean>(false);
  const [statusMessage, setStatusMessage] = useState<{ text: string; type: 'success' | 'error' } | null>(null);

  // Detect iOS Sandbox
  useEffect(() => {
    if (typeof window !== 'undefined' && navigator.userAgent) {
      const isIos = /iPad|iPhone|iPod/.test(navigator.userAgent);
      setIsIosDevice(isIos);
    }
  }, []);

  // Live Catalog Search
  useEffect(() => {
    if (!catalogQuery || catalogQuery.trim().length < 2) {
      setCatalogSuggestions([]);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const res = await apiClient.searchCatalog(catalogQuery.trim());
        setCatalogSuggestions(res.slice(0, 5));
        setShowSuggestions(true);
      } catch (err) {
        console.error(err);
      }
    }, 250);
    return () => clearTimeout(timer);
  }, [catalogQuery]);

  const totalAnnualSpend = Object.values(annualSpends).reduce((sum, val) => sum + (Number(val) || 0), 0);
  const monthlyEquivalent = Math.round(totalAnnualSpend / 12);

  const handleSpendChange = (cat: keyof AnnualSpendCategories, val: number) => {
    setAnnualSpends((prev) => ({ ...prev, [cat]: Math.max(0, val) }));
  };

  const handleAddCardFromCatalog = (item: CardCatalogItem) => {
    const newCard: UserHoldingsCard = {
      card_id: item.card_id,
      card_name: item.card_name,
      credit_limit_inr: 150000,
      current_outstanding_inr: 0,
      billing_cycle_day: 15,
      opened_month_year: new Date().toISOString().slice(0, 7),
      actual_annual_fee_inr: item.annual_fee_inr,
      is_anchor_oldest: cards.length === 0,
    };
    setCards([...cards, newCard]);
    setCatalogQuery('');
    setShowSuggestions(false);
  };

  const handleRemoveCard = (index: number) => {
    setCards(cards.filter((_, i) => i !== index));
  };

  const handleCardFieldChange = (index: number, field: keyof UserHoldingsCard, val: any) => {
    setCards((prev) => {
      const copy = [...prev];
      copy[index] = { ...copy[index], [field]: val };
      return copy;
    });
  };

  // Submit Holdings to Backend
  const handleSubmitHoldings = async () => {
    try {
      setLoading(true);
      setStatusMessage(null);

      // Convert Annual Spends to Monthly Spends for backend mapping
      const monthlySpendProfile: Record<string, number> = {
        upi_offline: Math.round(annualSpends.upi_daily / 12),
        online_shopping: Math.round(annualSpends.online_shopping / 12),
        utilities_bills: Math.round(annualSpends.utilities_bills / 12),
        dining_food_delivery: Math.round(annualSpends.groceries_dining / 24),
        groceries: Math.round(annualSpends.groceries_dining / 24),
        flights_hotels: Math.round(annualSpends.travel_flights_hotels / 12),
        international: Math.round(annualSpends.forex_international / 12),
        others: Math.round(annualSpends.tax_insurance_other / 12),
      };

      const payload = {
        has_no_credit_cards: hasNoCreditCards,
        cards: hasNoCreditCards ? [] : cards,
        monthly_spend_profile: monthlySpendProfile,
        annual_spends: annualSpends,
        sms_consent_granted: smsConsentGranted,
      };

      const res = await apiClient.submitHoldings(payload as any);
      setStatusMessage({
        text: res.message || 'Holdings and spend profile synchronized successfully!',
        type: 'success',
      });
    } catch (err: any) {
      setStatusMessage({
        text: err.message || 'Failed to sync holdings',
        type: 'error',
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="twp-card" style={{ border: '2px solid var(--twp-border)' }}>
      {/* Header */}
      <div className="twp-card-header">
        <div>
          <h2 className="twp-card-title">
            <span>💳</span> {isHindi ? 'कार्ड डिस्कवरी, पोर्टफोलियो व वार्षिक खर्च' : 'Card Discovery, Holdings & Annual Spend Sync'}
          </h2>
          <div className="twp-card-subtitle">
            {isHindi
              ? 'धारा 7.3: पोर्टफोलियो डिस्कवरी, ब्लैंक न्यू-टू-क्रेडिट टॉगल व वैधानिक DPDP सहमति'
              : 'Sections 5.2 & 7.3: Clean blank profile toggle, 1-by-1 catalog discovery, and annual spend matrix'}
          </div>
        </div>

        <div style={{ textAlign: 'right' }}>
          <div style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)' }}>
            {isHindi ? 'कुल वार्षिक खर्च:' : 'Total Annual Spends:'}
          </div>
          <div style={{ fontSize: '1.15rem', fontWeight: 800, color: 'var(--twp-gold)' }}>
            {formatInr(totalAnnualSpend)} <span style={{ fontSize: '0.75rem', fontWeight: 500, color: 'var(--twp-muted-gray)' }}>({formatInr(monthlyEquivalent)}/mo)</span>
          </div>
        </div>
      </div>

      {/* Status Message */}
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

      {/* 1. Blank Portfolio Toggle */}
      <div
        style={{
          padding: '12px 16px',
          backgroundColor: hasNoCreditCards ? 'var(--twp-soft-mint)' : 'var(--twp-warm-ivory)',
          border: `1px solid ${hasNoCreditCards ? 'var(--twp-gold)' : 'var(--twp-border)'}`,
          borderRadius: 'var(--radius-sm)',
          marginBottom: '18px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '10px',
        }}
      >
        <label style={{ display: 'flex', alignItems: 'center', gap: '10px', cursor: 'pointer' }}>
          <input
            type="checkbox"
            checked={hasNoCreditCards}
            onChange={(e) => setHasNoCreditCards(e.target.checked)}
            style={{ width: '18px', height: '18px', cursor: 'pointer' }}
          />
          <div>
            <div style={{ fontWeight: 700, fontSize: '0.875rem', color: 'var(--twp-dark-slate)' }}>
              {isHindi ? 'मेरे पास अभी कोई क्रेडिट कार्ड नहीं है (ब्लैंक न्यू-टू-क्रेडिट प्रोफाइल)' : 'I don\'t own any credit cards yet (Blank New-to-Credit Profile)'}
            </div>
            <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
              {isHindi
                ? 'सिफारिशों को केवल नए शून्य-वार्षिक शुल्क / एफडी-समर्थित कार्ड्स पर केंद्रित करता है बिना किसी डमी कार्ड के।'
                : 'Focuses engine exclusively on zero-fee starter & FD-secured cards without injecting synthetic dummy cards.'}
            </div>
          </div>
        </label>

        <span className={`zone-badge ${hasNoCreditCards ? 'zone-amber' : 'zone-green'}`}>
          {hasNoCreditCards ? 'Blank Portfolio Mode' : `${cards.length} Cards in Portfolio`}
        </span>
      </div>

      {/* 2. Existing Cards Section (Hidden if Blank Portfolio) */}
      {!hasNoCreditCards && (
        <div style={{ marginBottom: '22px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
            <h3 style={{ fontSize: '0.925rem', fontWeight: 700 }}>
              {isHindi ? 'मौजूदा क्रेडिट कार्ड पोर्टफोलियो:' : 'Existing Credit Cards Portfolio:'}
            </h3>
            <span style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
              1-by-1 Catalog Search & Manual Entry
            </span>
          </div>

          {/* Catalog Autocomplete Search Input */}
          <div style={{ position: 'relative', marginBottom: '14px' }}>
            <input
              type="text"
              placeholder={isHindi ? 'कैटलॉग से कार्ड खोजें व जोड़ें (उदा. HDFC Infinia, Axis Atlas, Kiwi RuPay)...' : 'Search & add card from catalog (e.g., HDFC Infinia, Axis Atlas, Kiwi, Regalia)...'}
              value={catalogQuery}
              onChange={(e) => setCatalogQuery(e.target.value)}
              className="form-input"
            />
            {showSuggestions && catalogSuggestions.length > 0 && (
              <div
                style={{
                  position: 'absolute',
                  top: '100%',
                  left: 0,
                  right: 0,
                  backgroundColor: '#FFFFFF',
                  border: '1px solid var(--twp-border)',
                  borderRadius: '0 0 var(--radius-sm) var(--radius-sm)',
                  boxShadow: 'var(--shadow-md)',
                  zIndex: 50,
                  maxHeight: '220px',
                  overflowY: 'auto',
                }}
              >
                {catalogSuggestions.map((item) => (
                  <div
                    key={item.card_id}
                    onClick={() => handleAddCardFromCatalog(item)}
                    style={{
                      padding: '8px 12px',
                      cursor: 'pointer',
                      borderBottom: '1px solid #F1F5F9',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center',
                      fontSize: '0.8rem',
                    }}
                    onMouseEnter={(e) => (e.currentTarget.style.backgroundColor = 'var(--twp-soft-mint)')}
                    onMouseLeave={(e) => (e.currentTarget.style.backgroundColor = '#FFFFFF')}
                  >
                    <div>
                      <strong>{item.card_name}</strong>{' '}
                      <span style={{ color: 'var(--twp-muted-gray)', fontSize: '0.72rem' }}>({item.bank_name})</span>
                    </div>
                    <span style={{ fontWeight: 600, color: 'var(--twp-gold)' }}>
                      + Add Card ({item.annual_fee_inr === 0 ? 'LTF' : formatInr(item.annual_fee_inr)})
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Cards List */}
          {cards.map((c, idx) => (
            <div
              key={idx}
              style={{
                backgroundColor: '#FFFFFF',
                border: '1px solid var(--twp-border)',
                borderRadius: 'var(--radius-sm)',
                padding: '14px',
                marginBottom: '10px',
                boxShadow: 'var(--shadow-sm)',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                  <span style={{ fontSize: '1.1rem' }}>💳</span>
                  <strong>{c.card_name || c.card_id}</strong>
                  {c.is_anchor_oldest && (
                    <span className="badge-tag" style={{ color: 'var(--twp-gold)', fontWeight: 700 }}>
                      ⚓ Anchor Card (Oldest)
                    </span>
                  )}
                </div>

                {cards.length > 1 && (
                  <button
                    onClick={() => handleRemoveCard(idx)}
                    style={{ background: 'none', border: 'none', color: 'var(--zone-red-text)', fontSize: '0.75rem', cursor: 'pointer' }}
                  >
                    ✕ Remove Card
                  </button>
                )}
              </div>

              {/* Card Inputs Grid */}
              <div className="grid-3" style={{ gap: '10px' }}>
                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label">{isHindi ? 'क्रेडिट लिमिट (₹)' : 'Credit Limit (INR)'}</label>
                  <input
                    type="number"
                    value={c.credit_limit_inr}
                    onChange={(e) => handleCardFieldChange(idx, 'credit_limit_inr', Number(e.target.value))}
                    className="form-input"
                    step={25000}
                  />
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label">{isHindi ? 'वर्तमान बकाया (₹)' : 'Current Outstanding (INR)'}</label>
                  <input
                    type="number"
                    value={c.current_outstanding_inr}
                    onChange={(e) => handleCardFieldChange(idx, 'current_outstanding_inr', Number(e.target.value))}
                    className="form-input"
                    step={5000}
                  />
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label">{isHindi ? 'बिलिंग तारीख (1–31)' : 'Statement Day (1–31)'}</label>
                  <input
                    type="number"
                    value={c.billing_cycle_day}
                    onChange={(e) => handleCardFieldChange(idx, 'billing_cycle_day', Number(e.target.value))}
                    min={1}
                    max={31}
                    className="form-input"
                  />
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label">{isHindi ? 'खोलने का माह/वर्ष (YYYY-MM)' : 'Opened Month/Year'}</label>
                  <input
                    type="month"
                    value={c.opened_month_year}
                    onChange={(e) => handleCardFieldChange(idx, 'opened_month_year', e.target.value)}
                    className="form-input"
                  />
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label">{isHindi ? 'वास्तविक वार्षिक शुल्क (₹)' : 'Actual Annual Fee (₹)'}</label>
                  <input
                    type="number"
                    value={c.actual_annual_fee_inr}
                    onChange={(e) => handleCardFieldChange(idx, 'actual_annual_fee_inr', Number(e.target.value))}
                    className="form-input"
                    step={500}
                  />
                </div>

                <div style={{ display: 'flex', alignItems: 'center', paddingTop: '18px' }}>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.75rem', cursor: 'pointer' }}>
                    <input
                      type="checkbox"
                      checked={c.is_anchor_oldest}
                      onChange={(e) => handleCardFieldChange(idx, 'is_anchor_oldest', e.target.checked)}
                    />
                    <span>Oldest Card (Anchor Lifespan)</span>
                  </label>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* 3. Annual Spend Categories Grid (7 Spec Categories) */}
      <div style={{ marginBottom: '20px' }}>
        <h3 style={{ fontSize: '0.925rem', fontWeight: 700, marginBottom: '6px' }}>
          {isHindi ? '7 श्रेणियों में वार्षिक जैविक खर्च (INR):' : 'Annual Organic Spends across Spec Categories (INR):'}
        </h3>
        <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)', marginBottom: '12px' }}>
          Enter annual totals; the engine automatically dissects monthly spending patterns for utilization routing.
        </div>

        <div className="grid-3" style={{ gap: '12px' }}>
          <div className="form-group">
            <label className="form-label">📱 UPI Daily & Offline QR (₹)</label>
            <input
              type="number"
              value={annualSpends.upi_daily}
              onChange={(e) => handleSpendChange('upi_daily', Number(e.target.value))}
              className="form-input"
              step={10000}
            />
            <div style={{ fontSize: '0.7rem', color: 'var(--twp-muted-gray)', marginTop: '2px' }}>
              {formatInr(annualSpends.upi_daily)}/yr
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">🛒 Online Shopping & E-Commerce (₹)</label>
            <input
              type="number"
              value={annualSpends.online_shopping}
              onChange={(e) => handleSpendChange('online_shopping', Number(e.target.value))}
              className="form-input"
              step={10000}
            />
            <div style={{ fontSize: '0.7rem', color: 'var(--twp-muted-gray)', marginTop: '2px' }}>
              {formatInr(annualSpends.online_shopping)}/yr
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">💡 Utilities, Bills & Recharges (₹)</label>
            <input
              type="number"
              value={annualSpends.utilities_bills}
              onChange={(e) => handleSpendChange('utilities_bills', Number(e.target.value))}
              className="form-input"
              step={5000}
            />
            <div style={{ fontSize: '0.7rem', color: 'var(--twp-muted-gray)', marginTop: '2px' }}>
              {formatInr(annualSpends.utilities_bills)}/yr
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">🥗 Groceries & Food Delivery (₹)</label>
            <input
              type="number"
              value={annualSpends.groceries_dining}
              onChange={(e) => handleSpendChange('groceries_dining', Number(e.target.value))}
              className="form-input"
              step={10000}
            />
            <div style={{ fontSize: '0.7rem', color: 'var(--twp-muted-gray)', marginTop: '2px' }}>
              {formatInr(annualSpends.groceries_dining)}/yr
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">✈️ Travel, Flights & Hotels (₹)</label>
            <input
              type="number"
              value={annualSpends.travel_flights_hotels}
              onChange={(e) => handleSpendChange('travel_flights_hotels', Number(e.target.value))}
              className="form-input"
              step={20000}
            />
            <div style={{ fontSize: '0.7rem', color: 'var(--twp-muted-gray)', marginTop: '2px' }}>
              {formatInr(annualSpends.travel_flights_hotels)}/yr
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">🌐 Forex & International Spends (₹)</label>
            <input
              type="number"
              value={annualSpends.forex_international}
              onChange={(e) => handleSpendChange('forex_international', Number(e.target.value))}
              className="form-input"
              step={10000}
            />
            <div style={{ fontSize: '0.7rem', color: 'var(--twp-muted-gray)', marginTop: '2px' }}>
              {formatInr(annualSpends.forex_international)}/yr
            </div>
          </div>

          <div className="form-group">
            <label className="form-label">🛡️ Tax, Insurance & Others (₹)</label>
            <input
              type="number"
              value={annualSpends.tax_insurance_other}
              onChange={(e) => handleSpendChange('tax_insurance_other', Number(e.target.value))}
              className="form-input"
              step={10000}
            />
            <div style={{ fontSize: '0.7rem', color: 'var(--twp-muted-gray)', marginTop: '2px' }}>
              {formatInr(annualSpends.tax_insurance_other)}/yr
            </div>
          </div>
        </div>
      </div>

      {/* 4. Statutory Platform & Consent Box */}
      <div
        style={{
          padding: '12px 14px',
          backgroundColor: '#F8FAFC',
          border: '1px solid var(--twp-border)',
          borderRadius: 'var(--radius-sm)',
          marginBottom: '18px',
          fontSize: '0.78rem',
        }}
      >
        {isIosDevice ? (
          <div style={{ color: '#0369A1' }}>
            <strong>ℹ️ iOS SMS Sandbox Restriction:</strong> Apple iOS explicitly restricts third-party SMS inbox access.
            Automatic SMS statement reading is securely disabled on iOS; all spends are declared via the above input matrix or DPDP-compliant Email OAuth.
          </div>
        ) : (
          <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer' }}>
            <input
              type="checkbox"
              checked={smsConsentGranted}
              onChange={(e) => setSmsConsentGranted(e.target.checked)}
            />
            <span>
              {isHindi
                ? 'वैकल्पिक: स्वचालित विवरण आयात के लिए DPDP सहमति दें (कोई व्यक्तिगत संदेश कभी नहीं पढ़ा जाता)।'
                : 'Optional: Grant DPDP consent for automated statement aggregator sync (Zero personal messages accessed; financial tokens only).'}
            </span>
          </label>
        )}
      </div>

      {/* Submit Button */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <button
          onClick={handleSubmitHoldings}
          disabled={loading}
          className="twp-btn twp-btn-primary"
          style={{ padding: '10px 20px', fontWeight: 600 }}
        >
          {loading ? 'Synchronizing Holdings...' : 'Save Holdings & Spends to Session (POST /holdings)'}
        </button>

        <span style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
          Session: <strong>{mode === 'guest' ? 'Ephemeral (Zero DB writes)' : 'Authenticated (Postgres)'}</strong>
        </span>
      </div>
    </div>
  );
};
