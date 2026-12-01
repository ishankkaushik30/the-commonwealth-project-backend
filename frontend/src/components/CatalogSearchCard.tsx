/**
 * The Wealth Project — Unbiased Card Catalog Search & Filter Card
 * Parent Legal Entity: J Qube Innovations Private Limited
 * Section 7.4: 100% Mathematical Net ROI, 0% Commission
 */

import React, { useState, useEffect, useRef } from 'react';
import { apiClient } from '../api/client';
import { CardCatalogItem } from '../api/types';
import { formatInr } from '../utils/currencyFormatter';

/**
 * Safe Array Normalization helper: guarantees a CardCatalogItem[] array
 * regardless of whether the API returns a raw array, an object with a wrapper
 * (.cards, .items, .results, .data), or an unexpected error payload.
 */
function normalizeCards(res: any): CardCatalogItem[] {
  if (!res) return [];
  if (Array.isArray(res)) return res;
  if (Array.isArray(res.cards)) return res.cards;
  if (Array.isArray(res.items)) return res.items;
  if (Array.isArray(res.results)) return res.results;
  if (Array.isArray(res.data?.cards)) return res.data.cards;
  if (Array.isArray(res.data)) return res.data;
  return [];
}

export const CatalogSearchCard: React.FC = () => {
  const [query, setQuery] = useState<string>('');
  const [tier, setTier] = useState<string>('');
  const [cards, setCards] = useState<CardCatalogItem[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Monotonically increasing request ID to prevent race conditions / stale responses
  const activeRequestId = useRef<number>(0);

  const fetchCards = async (searchQuery = query, tierFilter = tier) => {
    const requestId = ++activeRequestId.current;
    setLoading(true);
    setError(null);

    try {
      const res = await apiClient.searchCatalog(searchQuery, tierFilter);
      // Only commit to state if this is still the latest active request
      if (requestId === activeRequestId.current) {
        const safeCards = normalizeCards(res);
        setCards(safeCards);
      }
    } catch (err: any) {
      if (requestId === activeRequestId.current) {
        setError(err.message || 'Failed to fetch catalog cards. Please check connection.');
        setCards([]);
      }
    } finally {
      if (requestId === activeRequestId.current) {
        setLoading(false);
      }
    }
  };

  // Re-fetch when tier changes, guarding against stale responses
  useEffect(() => {
    fetchCards(query, tier);
  }, [tier]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    fetchCards(query, tier);
  };

  const handleResetFilters = () => {
    setQuery('');
    setTier('');
    fetchCards('', '');
  };

  return (
    <div className="twp-card">
      <div className="twp-card-header">
        <div>
          <h2 className="twp-card-title">
            <span>🔍</span> Card Catalog & Fiduciary Matrix
          </h2>
          <div className="twp-card-subtitle">
            Section 7.4: 0% Affiliate Kickbacks • 100% Unbiased Algorithm • Real-Time Index
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span className="badge-tag" style={{ fontWeight: 600 }}>
            {cards.length} {cards.length === 1 ? 'Card' : 'Cards'} in Index
          </span>
          {(query || tier) && (
            <button
              onClick={handleResetFilters}
              className="twp-btn twp-btn-secondary"
              style={{ fontSize: '0.72rem', padding: '3px 8px' }}
            >
              Reset Filters
            </button>
          )}
        </div>
      </div>

      {/* Visible Error Banner */}
      {error && (
        <div
          style={{
            padding: '10px 14px',
            backgroundColor: 'var(--zone-red-bg)',
            border: '1px solid var(--zone-red-border)',
            color: 'var(--zone-red-text)',
            borderRadius: 'var(--radius-sm)',
            fontSize: '0.825rem',
            marginBottom: '14px',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
          }}
        >
          <span>
            <strong>Error:</strong> {error}
          </span>
          <button
            onClick={() => fetchCards(query, tier)}
            className="twp-btn twp-btn-secondary"
            style={{ fontSize: '0.72rem', padding: '2px 8px' }}
          >
            Retry
          </button>
        </div>
      )}

      {/* Search and Spec Tier Selector Form */}
      <form onSubmit={handleSearch} style={{ display: 'flex', gap: '8px', marginBottom: '16px', flexWrap: 'wrap' }}>
        <input
          type="text"
          placeholder="Search card by name or bank (e.g., Regalia, Kiwi, Infinia, Amazon, Atlas)..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="form-input"
          style={{ flex: 1, minWidth: '240px' }}
        />

        {/* Spec Tier Alignment: matches TIER_1 through TIER_5 from The Wealth Project spec */}
        <select
          value={tier}
          onChange={(e) => setTier(e.target.value)}
          className="form-select"
          style={{ width: 'auto', minWidth: '220px', fontWeight: 500 }}
        >
          <option value="">All Income Tiers (All Brackets)</option>
          <option value="TIER_1_UP_TO_20K">Tier 1: Up to ₹20k (Entry / Student / Credit-Builder)</option>
          <option value="TIER_2_20K_TO_50K">Tier 2: ₹20k - ₹50k (Everyday Essentials & Utilities)</option>
          <option value="TIER_3_50K_TO_1_5L">Tier 3: ₹50k - ₹1.5L (Mid-Tier Lifestyle & Travel)</option>
          <option value="TIER_4_1_5L_TO_3L">Tier 4: ₹1.5L - ₹3L (Premium Travel & Dining)</option>
          <option value="TIER_5_3L_PLUS">Tier 5: ₹3L+ (Ultra High Net Worth & Luxury Points)</option>
        </select>

        <button type="submit" disabled={loading} className="twp-btn twp-btn-primary">
          {loading ? 'Searching...' : 'Search'}
        </button>
      </form>

      {/* Cards Table */}
      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.8rem' }}>
          <thead>
            <tr style={{ backgroundColor: 'var(--twp-warm-ivory)', borderBottom: '2px solid var(--twp-border)' }}>
              <th style={{ padding: '10px 8px', textAlign: 'left' }}>Card Name & Bank</th>
              <th style={{ padding: '10px 8px', textAlign: 'left' }}>Network</th>
              <th style={{ padding: '10px 8px', textAlign: 'right' }}>Annual Fee</th>
              <th style={{ padding: '10px 8px', textAlign: 'left' }}>Reward Type</th>
              <th style={{ padding: '10px 8px', textAlign: 'right' }}>Base Reward</th>
              <th style={{ padding: '10px 8px', textAlign: 'center' }}>RuPay UPI</th>
              <th style={{ padding: '10px 8px', textAlign: 'center' }}>Lounges</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={7} style={{ padding: '32px', textAlign: 'center', color: 'var(--twp-muted-gray)' }}>
                  Loading catalog cards...
                </td>
              </tr>
            ) : cards.length === 0 ? (
              /* Clean Empty State Row */
              <tr>
                <td
                  colSpan={7}
                  style={{
                    padding: '36px 16px',
                    textAlign: 'center',
                    backgroundColor: '#FAFAF9',
                    color: 'var(--twp-muted-gray)',
                  }}
                >
                  <div style={{ fontSize: '1.4rem', marginBottom: '6px' }}>📭</div>
                  <div style={{ fontWeight: 600, color: 'var(--twp-dark-slate)', marginBottom: '4px' }}>
                    No matching cards found
                  </div>
                  <div style={{ fontSize: '0.75rem', maxWidth: '420px', margin: '0 auto' }}>
                    {query || tier
                      ? `No cards matched query "${query || 'any'}" in tier "${tier || 'all'}". Try adjusting your filters or search term.`
                      : 'No cards are currently available in the catalog store.'}
                  </div>
                </td>
              </tr>
            ) : (
              /* Render Normalized Cards with Field Fallbacks */
              cards.map((card, idx) => {
                const cardKey = card?.card_id || `card-${idx}`;
                const cardName = card?.card_name || 'Unnamed Card';
                const bankName = card?.bank_name || '—';
                const network = card?.card_network || 'VISA';
                const fee = card?.annual_fee_inr ?? 0;
                const rewardType = card?.reward_currency_type || 'CASHBACK';
                const rewardRate = typeof card?.base_reward_rate_pct === 'number' ? `${card.base_reward_rate_pct}%` : '—';
                const isUpi = Boolean(card?.is_rupay_upi);
                const domLounges = card?.domestic_lounges_per_year ?? 0;
                const intlLounges = card?.intl_lounges_per_year ?? 0;

                return (
                  <tr key={cardKey} style={{ borderBottom: '1px solid var(--twp-border)' }}>
                    <td style={{ padding: '8px' }}>
                      <strong style={{ color: 'var(--twp-dark-slate)' }}>{cardName}</strong>
                      <div style={{ fontSize: '0.7rem', color: 'var(--twp-muted-gray)' }}>{bankName}</div>
                    </td>
                    <td style={{ padding: '8px' }}>
                      <span className="badge-tag">{network}</span>
                    </td>
                    <td style={{ padding: '8px', textAlign: 'right', fontWeight: 600 }}>
                      {fee === 0 ? 'LTF (₹0)' : formatInr(fee)}
                    </td>
                    <td style={{ padding: '8px' }}>
                      <span style={{ fontSize: '0.75rem' }}>{rewardType}</span>
                    </td>
                    <td style={{ padding: '8px', textAlign: 'right', color: 'var(--zone-green-text)', fontWeight: 600 }}>
                      {rewardRate}
                    </td>
                    <td style={{ padding: '8px', textAlign: 'center' }}>
                      {isUpi ? (
                        <span className="zone-badge zone-green" style={{ fontSize: '0.7rem' }}>
                          ✓ RuPay QR
                        </span>
                      ) : (
                        <span style={{ color: 'var(--twp-muted-gray)' }}>—</span>
                      )}
                    </td>
                    <td style={{ padding: '8px', textAlign: 'center', fontSize: '0.75rem' }}>
                      {domLounges} Dom / {intlLounges} Intl
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
