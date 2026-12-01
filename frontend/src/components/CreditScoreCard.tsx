/**
 * The Wealth Project — Credit Score Ingestion Test Card
 * Parent Legal Entity: J Qube Innovations Private Limited
 * Supports Manual Score Entry, 1-Tap 3PP Soft-Pull, and CIBIL PDF Upload
 */

import React, { useState } from 'react';
import { apiClient } from '../api/client';
import { SoftPullInitiateResponse, SoftPullVerifyResponse } from '../api/types';
import { formatInr } from '../utils/currencyFormatter';

export const CreditScoreCard: React.FC = () => {
  const [tab, setTab] = useState<'manual' | 'softpull' | 'pdf'>('softpull');

  // Manual State
  const [manualScore, setManualScore] = useState<number>(750);
  const [manualConsent, setManualConsent] = useState<boolean>(true);
  const [manualStatus, setManualStatus] = useState<string | null>(null);

  // Soft-Pull State
  const [pan, setPan] = useState<string>('ABCDE1234F');
  const [dob, setDob] = useState<string>('1990-05-15');
  const [consentVersion] = useState<string>('2026.1');
  const [initiateData, setInitiateData] = useState<SoftPullInitiateResponse | null>(null);
  const [otp, setOtp] = useState<string>('123456');
  const [verifyData, setVerifyData] = useState<SoftPullVerifyResponse | null>(null);
  const [softPullStatus, setSoftPullStatus] = useState<string | null>(null);

  // PDF State
  const [pdfFile, setPdfFile] = useState<File | null>(null);
  const [pdfPassword, setPdfPassword] = useState<string>('');
  const [pdfStatus, setPdfStatus] = useState<string | null>(null);

  const [loading, setLoading] = useState<boolean>(false);

  // Manual Submission
  const handleManualSubmit = async () => {
    try {
      setLoading(true);
      setManualStatus(null);
      const res = await apiClient.recordManualCreditScore({
        score: manualScore,
        dpdp_consent: manualConsent,
      });
      setManualStatus(`Success: ${res.message || 'Score recorded'}`);
    } catch (err: any) {
      setManualStatus(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  // 1-Tap Soft-Pull Initiate
  const handleInitiateSoftPull = async () => {
    try {
      setLoading(true);
      setSoftPullStatus(null);
      const res = await apiClient.initiateSoftPull({
        pan_number: pan,
        date_of_birth: dob,
        dpdp_consent_version: consentVersion,
        consent_granted: true,
      });
      setInitiateData(res);
      setSoftPullStatus(`OTP dispatched to masked mobile ${res.otp_sent_to_masked_mobile}`);
    } catch (err: any) {
      setSoftPullStatus(`Initiate Failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  // 1-Tap Soft-Pull Verify OTP
  const handleVerifyOtp = async () => {
    if (!initiateData?.reference_id) return;
    try {
      setLoading(true);
      setSoftPullStatus(null);
      const res = await apiClient.verifySoftPullOtp({
        reference_id: initiateData.reference_id,
        otp_code: otp,
      });
      setVerifyData(res);
      setSoftPullStatus(`Successfully verified! Official Bureau Score: ${res.credit_score}`);
    } catch (err: any) {
      setSoftPullStatus(`Verification Failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  // PDF Upload
  const handlePdfUpload = async () => {
    if (!pdfFile) return;
    try {
      setLoading(true);
      setPdfStatus(null);
      const res = await apiClient.uploadCibilPdf(pdfFile, pdfPassword || undefined, true);
      setPdfStatus(`PDF Extracted! Score: ${res.extracted_report?.official_credit_score || 'Parsed'}`);
    } catch (err: any) {
      setPdfStatus(`Upload Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="twp-card">
      <div className="twp-card-header">
        <div>
          <h2 className="twp-card-title">
            <span>📊</span> Credit Score Ingestion Pipeline
          </h2>
          <div className="twp-card-subtitle">
            Indian Sovereignty encrypted vault & DPDP-compliant ingestion rails
          </div>
        </div>

        {/* Tab Switcher */}
        <div style={{ display: 'flex', gap: '4px' }}>
          <button
            onClick={() => setTab('softpull')}
            className={`twp-btn ${tab === 'softpull' ? 'twp-btn-primary' : 'twp-btn-secondary'}`}
            style={{ fontSize: '0.75rem', padding: '4px 8px' }}
          >
            1-Tap Soft Pull (Phase 2)
          </button>
          <button
            onClick={() => setTab('manual')}
            className={`twp-btn ${tab === 'manual' ? 'twp-btn-primary' : 'twp-btn-secondary'}`}
            style={{ fontSize: '0.75rem', padding: '4px 8px' }}
          >
            Manual Entry
          </button>
          <button
            onClick={() => setTab('pdf')}
            className={`twp-btn ${tab === 'pdf' ? 'twp-btn-primary' : 'twp-btn-secondary'}`}
            style={{ fontSize: '0.75rem', padding: '4px 8px' }}
          >
            CIBIL PDF
          </button>
        </div>
      </div>

      {/* Soft-Pull Tab */}
      {tab === 'softpull' && (
        <div>
          <div className="grid-2" style={{ marginBottom: '14px' }}>
            <div className="form-group">
              <label className="form-label">PAN Number (Format: ^[A-Z]{'{5}'}[0-9]{'{4}'}[A-Z]{'{1}'}$)</label>
              <input
                type="text"
                value={pan}
                onChange={(e) => setPan(e.target.value.toUpperCase())}
                className="form-input"
                maxLength={10}
              />
            </div>

            <div className="form-group">
              <label className="form-label">Date of Birth (YYYY-MM-DD)</label>
              <input
                type="date"
                value={dob}
                onChange={(e) => setDob(e.target.value)}
                className="form-input"
              />
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
            <span style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)' }}>
              DPDP Consent Version: {consentVersion} (90-Day Refresh Throttle Enforced)
            </span>
            <button
              onClick={handleInitiateSoftPull}
              disabled={loading || pan.length !== 10}
              className="twp-btn twp-btn-primary"
            >
              {loading ? 'Initiating...' : '1. Initiate 1-Tap Soft Pull'}
            </button>
          </div>

          {initiateData && (
            <div
              style={{
                backgroundColor: 'var(--twp-soft-mint)',
                border: '1px solid var(--twp-border)',
                borderRadius: 'var(--radius-sm)',
                padding: '12px',
                marginTop: '12px',
              }}
            >
              <div style={{ fontSize: '0.8rem', fontWeight: 600, marginBottom: '8px' }}>
                Step 2: Enter Bureau OTP (Mock OTP: 123456)
              </div>
              <div style={{ display: 'flex', gap: '8px' }}>
                <input
                  type="text"
                  value={otp}
                  onChange={(e) => setOtp(e.target.value)}
                  className="form-input"
                  style={{ width: '140px' }}
                  maxLength={6}
                />
                <button
                  onClick={handleVerifyOtp}
                  disabled={loading || otp.length < 4}
                  className="twp-btn twp-btn-primary"
                >
                  {loading ? 'Verifying...' : 'Verify OTP & Hydrate Portfolio'}
                </button>
              </div>
            </div>
          )}

          {verifyData && (
            <div
              style={{
                marginTop: '14px',
                padding: '12px',
                backgroundColor: 'var(--zone-green-bg)',
                borderRadius: 'var(--radius-sm)',
                border: '1px solid var(--zone-green-border)',
              }}
            >
              <div style={{ fontWeight: 700, color: 'var(--zone-green-text)', fontSize: '0.95rem' }}>
                ✓ Official Bureau Score: {verifyData.credit_score} / 900
              </div>
              <div style={{ fontSize: '0.8rem', color: 'var(--zone-green-text)', marginTop: '4px' }}>
                Active Cards: {verifyData.active_cards_count} • Active Loans: {verifyData.active_loans_count} • Total Limit: {formatInr(verifyData.total_credit_limit)} • Outstanding: {formatInr(verifyData.total_outstanding)} ({verifyData.utilization_pct}%)
              </div>
            </div>
          )}

          {softPullStatus && (
            <div style={{ marginTop: '10px', fontSize: '0.8rem', color: 'var(--twp-dark-slate)' }}>
              {softPullStatus}
            </div>
          )}
        </div>
      )}

      {/* Manual Tab */}
      {tab === 'manual' && (
        <div>
          <div className="grid-2" style={{ marginBottom: '14px' }}>
            <div className="form-group">
              <label className="form-label">Self-Declared Score (300 - 900)</label>
              <input
                type="number"
                value={manualScore}
                onChange={(e) => setManualScore(Number(e.target.value))}
                min={300}
                max={900}
                className="form-input"
              />
            </div>
            <div className="form-group" style={{ display: 'flex', alignItems: 'center', gap: '8px', paddingTop: '24px' }}>
              <input
                type="checkbox"
                id="manual-dpdp"
                checked={manualConsent}
                onChange={(e) => setManualConsent(e.target.checked)}
              />
              <label htmlFor="manual-dpdp" style={{ fontSize: '0.8rem', cursor: 'pointer' }}>
                I acknowledge DPDP consent for self-declared score processing
              </label>
            </div>
          </div>
          <button onClick={handleManualSubmit} disabled={loading} className="twp-btn twp-btn-primary">
            {loading ? 'Submitting...' : 'Submit Self-Declared Score'}
          </button>
          {manualStatus && (
            <div style={{ marginTop: '10px', fontSize: '0.8rem', color: 'var(--twp-dark-slate)' }}>
              {manualStatus}
            </div>
          )}
        </div>
      )}

      {/* PDF Tab */}
      {tab === 'pdf' && (
        <div>
          <div className="grid-2" style={{ marginBottom: '14px' }}>
            <div className="form-group">
              <label className="form-label">Official CIBIL PDF File</label>
              <input
                type="file"
                accept=".pdf"
                onChange={(e) => setPdfFile(e.target.files?.[0] || null)}
                className="form-input"
              />
            </div>
            <div className="form-group">
              <label className="form-label">PDF Password (if protected)</label>
              <input
                type="password"
                placeholder="e.g., first 4 chars + DOB"
                value={pdfPassword}
                onChange={(e) => setPdfPassword(e.target.value)}
                className="form-input"
              />
            </div>
          </div>
          <button
            onClick={handlePdfUpload}
            disabled={loading || !pdfFile}
            className="twp-btn twp-btn-primary"
          >
            {loading ? 'Decrypting in Volatile Memory...' : 'Upload & Parse CIBIL PDF (₹0 Variable Cost)'}
          </button>
          {pdfStatus && (
            <div style={{ marginTop: '10px', fontSize: '0.8rem', color: 'var(--twp-dark-slate)' }}>
              {pdfStatus}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
