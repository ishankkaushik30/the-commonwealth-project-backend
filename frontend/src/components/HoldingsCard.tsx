/**
 * The Wealth Project — Holdings & User Spend Profile Card
 * Parent Legal Entity: J Qube Innovations Private Limited
 */

import React, { useState } from 'react';
import { apiClient } from '../api/client';
import { SpendCategoryVector, UserHoldingsCardInput, UserHoldingsPayload } from '../api/types';
import { formatInr } from '../utils/currencyFormatter';

interface HoldingsCardProps {
  onHoldingsUpdated?: () => void;
}

export const HoldingsCard: React.FC<HoldingsCardProps> = ({ onHoldingsUpdated }) => {
  const [hasNoCards, setHasNoCards] = useState<boolean>(false);
  const [monthlyIncome, setMonthlyIncome] = useState<number>(150000);

  // Spend Categories
  const [spends, setSpends] = useState<SpendCategoryVector>({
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
  });

  // Existing Cards
  const [cards, setCards] = useState<UserHoldingsCardInput[]>([
    {
      card_id: 'HDFC_REGALIA_GOLD',
      credit_limit: 300000,
      current_outstanding: 45000,
      is_oldest_card: true,
      opened_month_year: '2020-03',
    },
  ]);

  const [loading, setLoading] = useState<boolean>(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const totalMonthlySpend = Object.values(spends).reduce((a, b) => a + b, 0);

  const handleSpendChange = (cat: keyof SpendCategoryVector, val: number) => {
    setSpends((prev) => ({ ...prev, [cat]: Math.max(0, val) }));
  };

  const handleAddCard = () => {
    setCards((prev) => [
      ...prev,
      {
        card_id: 'ICICI_AMAZON_PAY',
        credit_limit: 200000,
        current_outstanding: 15000,
        is_oldest_card: false,
        opened_month_year: '2022-06',
      },
    ]);
  };

  const handleRemoveCard = (index: number) => {
    setCards((prev) => prev.filter((_, i) => i !== index));
  };

  const handleCardFieldChange = (index: number, field: keyof UserHoldingsCardInput, val: any) => {
    setCards((prev) => {
      const copy = [...prev];
      copy[index] = { ...copy[index], [field]: val };
      return copy;
    });
  };

  const handleSubmit = async () => {
    try {
      setLoading(true);
      setStatusMsg(null);
      const payload: UserHoldingsPayload = {
        has_no_credit_cards: hasNoCards,
        monthly_income: monthlyIncome,
        monthly_spends: spends,
        existing_cards: hasNoCards ? [] : cards,
        recent_hard_inquiries_6m: 1,
      };

      const res = await apiClient.submitHoldings(payload);
      setStatusMsg(`Success: ${res.message || 'Holdings submitted'}`);
      if (onHoldingsUpdated) onHoldingsUpdated();
    } catch (err: any) {
      setStatusMsg(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="twp-card">
      <div className="twp-card-header">
        <div>
          <h2 className="twp-card-title">
            <span>💼</span> User Holdings & Organic Spend Vector
          </h2>
          <div className="twp-card-subtitle">
            Configure monthly organic category spends & existing credit card portfolio
          </div>
        </div>
        <div style={{ textAlign: 'right' }}>
          <span style={{ fontSize: '0.8rem', color: 'var(--twp-muted-gray)' }}>Total Monthly Spend:</span>{' '}
          <strong style={{ fontSize: '1.05rem', color: 'var(--twp-gold)' }}>{formatInr(totalMonthlySpend)}</strong>
        </div>
      </div>

      {/* Income & Blank Portfolio Toggle */}
      <div className="grid-2" style={{ marginBottom: '16px' }}>
        <div className="form-group">
          <label className="form-label">Monthly In-Hand Income (INR)</label>
          <input
            type="number"
            value={monthlyIncome}
            onChange={(e) => setMonthlyIncome(Number(e.target.value))}
            className="form-input"
            step={10000}
          />
        </div>

        <div style={{ display: 'flex', alignItems: 'center', paddingTop: '20px' }}>
          <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer', fontSize: '0.85rem' }}>
            <input
              type="checkbox"
              checked={hasNoCards}
              onChange={(e) => setHasNoCards(e.target.checked)}
            />
            <span>
              <strong>Blank Portfolio Mode</strong> (I currently have no credit cards)
            </span>
          </label>
        </div>
      </div>

      {/* Spend Categories Grid */}
      <h4 style={{ fontSize: '0.85rem', fontWeight: 600, marginBottom: '10px' }}>
        Organic Monthly Spends by Category (INR):
      </h4>
      <div className="grid-3" style={{ marginBottom: '16px' }}>
        {Object.entries(spends).map(([cat, val]) => (
          <div key={cat} className="form-group">
            <label className="form-label" style={{ textTransform: 'capitalize' }}>
              {cat.replace(/_/g, ' ')}
            </label>
            <input
              type="number"
              value={val}
              onChange={(e) => handleSpendChange(cat as keyof SpendCategoryVector, Number(e.target.value))}
              className="form-input"
              step={1000}
            />
          </div>
        ))}
      </div>

      {/* Existing Cards Section (Hidden if Blank Portfolio) */}
      {!hasNoCards && (
        <div style={{ marginBottom: '16px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
            <h4 style={{ fontSize: '0.85rem', fontWeight: 600 }}>
              Existing Credit Cards ({cards.length}):
            </h4>
            <button onClick={handleAddCard} className="twp-btn twp-btn-secondary" style={{ fontSize: '0.75rem', padding: '3px 8px' }}>
              + Add Card
            </button>
          </div>

          {cards.map((c, idx) => (
            <div
              key={idx}
              style={{
                backgroundColor: 'var(--twp-soft-mint)',
                border: '1px solid var(--twp-border)',
                borderRadius: 'var(--radius-sm)',
                padding: '12px',
                marginBottom: '10px',
              }}
            >
              <div className="grid-3" style={{ gap: '10px', alignItems: 'center' }}>
                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label">Card ID</label>
                  <input
                    type="text"
                    value={c.card_id}
                    onChange={(e) => handleCardFieldChange(idx, 'card_id', e.target.value)}
                    className="form-input"
                  />
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label">Credit Limit (INR)</label>
                  <input
                    type="number"
                    value={c.credit_limit}
                    onChange={(e) => handleCardFieldChange(idx, 'credit_limit', Number(e.target.value))}
                    className="form-input"
                    step={25000}
                  />
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label">Current Outstanding (INR)</label>
                  <input
                    type="number"
                    value={c.current_outstanding}
                    onChange={(e) => handleCardFieldChange(idx, 'current_outstanding', Number(e.target.value))}
                    className="form-input"
                    step={5000}
                  />
                </div>
              </div>

              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '8px' }}>
                <label style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.75rem', cursor: 'pointer' }}>
                  <input
                    type="checkbox"
                    checked={c.is_oldest_card}
                    onChange={(e) => handleCardFieldChange(idx, 'is_oldest_card', e.target.checked)}
                  />
                  <span>Oldest Card (Anchor protection rule applies)</span>
                </label>

                {cards.length > 1 && (
                  <button
                    onClick={() => handleRemoveCard(idx)}
                    style={{ background: 'none', border: 'none', color: 'var(--zone-red-text)', fontSize: '0.75rem', cursor: 'pointer' }}
                  >
                    Remove
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Submit Button */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <button
          onClick={handleSubmit}
          disabled={loading}
          className="twp-btn twp-btn-primary"
        >
          {loading ? 'Submitting...' : 'Save Holdings to Session'}
        </button>

        {statusMsg && (
          <span
            style={{
              fontSize: '0.85rem',
              color: statusMsg.startsWith('Error') ? 'var(--zone-red-text)' : 'var(--zone-green-text)',
            }}
          >
            {statusMsg}
          </span>
        )}
      </div>
    </div>
  );
};
