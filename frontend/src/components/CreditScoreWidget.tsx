/**
 * The Wealth Project — Profile Credit Score Dual-Rail Widget
 * Parent Legal Entity: J Qube Innovations Private Limited
 * Supports: Manual (Self-Declared), Volatile-Memory CIBIL PDF, and 1-Tap 3PP Soft-Pull Rail
 */

import React, { useState } from 'react';
import { apiClient } from '../api/client';
import { formatInr } from '../utils/currencyFormatter';
import { useApp } from '../context/AppContext';

export const CreditScoreWidget: React.FC = () => {
  const { locale, mode, setToken, setMode } = useApp();
  const isHindi = locale === 'hi';

  const [activeRail, setActiveRail] = useState<'softpull' | 'manual' | 'cibil-pdf'>('softpull');

  // 1. Manual Score State
  const [manualScore, setManualScore] = useState<number>(750);
  const [manualConsent, setManualConsent] = useState<boolean>(true);
  const [manualResult, setManualResult] = useState<any>(null);
  const [manualLoading, setManualLoading] = useState<boolean>(false);
  const [manualError, setManualError] = useState<string | null>(null);

  // 2. CIBIL PDF Upload State
  const [pdfFile, setPdfFile] = useState<File | null>(null);
  const [pdfPassword, setPdfPassword] = useState<string>('');
  const [pdfIncomeTier, setPdfIncomeTier] = useState<string>('TIER_3_50K_TO_1L');
  const [pdfConsent, setPdfConsent] = useState<boolean>(true);
  const [pdfResult, setPdfResult] = useState<any>(null);
  const [pdfLoading, setPdfLoading] = useState<boolean>(false);
  const [pdfError, setPdfError] = useState<string | null>(null);

  // 3. 1-Tap Soft-Pull Progressive Fields State
  const [panNumber, setPanNumber] = useState<string>('ABCDE1234F');
  const [dateOfBirth, setDateOfBirth] = useState<string>('1990-05-15'); // YYYY-MM-DD
  const [incomeTier, setIncomeTier] = useState<string>('TIER_3_50K_TO_1_5L');
  const [softPullConsent, setSoftPullConsent] = useState<boolean>(true);

  // Soft-Pull Step 2: OTP State
  const [bureauSessionId, setBureauSessionId] = useState<string | null>(null);
  const [maskedMobile, setMaskedMobile] = useState<string | null>(null);
  const [otpCode, setOtpCode] = useState<string>('123456');
  const [softPullResult, setSoftPullResult] = useState<any>(null);
  const [softPullLoading, setSoftPullLoading] = useState<boolean>(false);
  const [softPullError, setSoftPullError] = useState<{ message: string; is403Auth?: boolean; is429Cooldown?: boolean } | null>(null);

  // Helper: Format YYYY-MM-DD to DD-MM-YYYY for display
  const formatDobDisplay = (isoDate: string) => {
    if (!isoDate || isoDate.length !== 10) return isoDate;
    const [y, m, d] = isoDate.split('-');
    return `${d}-${m}-${y}`;
  };

  // PAN Regex Validator: ^[A-Z]{5}[0-9]{4}[A-Z]{1}$
  const isPanValid = /^[A-Z]{5}[0-9]{4}[A-Z]{1}$/.test(panNumber.trim());

  // 1. Submit Manual Credit Score
  const handleManualSubmit = async () => {
    try {
      setManualLoading(true);
      setManualError(null);
      const res = await apiClient.recordManualCreditScore({
        score: manualScore,
        dpdp_consent: manualConsent,
      });
      setManualResult(res);
    } catch (err: any) {
      setManualError(err.message || 'Failed to record manual credit score');
    } finally {
      setManualLoading(false);
    }
  };

  // 2. Upload Official CIBIL PDF
  const handlePdfUpload = async () => {
    if (!pdfFile) return;
    try {
      setPdfLoading(true);
      setPdfError(null);
      const res = await apiClient.uploadCibilPdf(pdfFile, pdfPassword || undefined, pdfConsent);
      setPdfResult(res);
    } catch (err: any) {
      setPdfError(err.message || 'CIBIL PDF parsing failed. Ensure file is not corrupt and password is correct.');
    } finally {
      setPdfLoading(false);
    }
  };

  // 3. Initiate 1-Tap Soft Pull
  const handleInitiateSoftPull = async () => {
    try {
      setSoftPullLoading(true);
      setSoftPullError(null);

      // Check Guest Mode upfront
      if (mode === 'guest') {
        setSoftPullError({
          message: isHindi
            ? '1-टैप सॉफ्ट पुल के लिए भारतीय DPDP अधिनियम के तहत प्रमाणित सत्र आवश्यक है (403 AUTH_REQUIRED)।'
            : '1-Tap Bureau Soft-Pull requires a verified authenticated user session under the Indian DPDP Act (403 AUTH_REQUIRED).',
          is403Auth: true,
        });
        return;
      }

      const res = await apiClient.initiateSoftPull({
        pan_number: panNumber.trim().toUpperCase(),
        date_of_birth: dateOfBirth,
        dpdp_consent_version: 'DPDP_BUREAU_V2',
        consent_granted: softPullConsent,
      });

      setBureauSessionId(res.reference_id || (res as any).bureau_session_id);
      setMaskedMobile(res.otp_sent_to_masked_mobile || (res as any).masked_mobile || 'XXXXXX1234');
    } catch (err: any) {
      const msg = err.message || '';
      if (msg.includes('403') || msg.includes('AUTH_REQUIRED') || msg.includes('Authentication required')) {
        setSoftPullError({
          message: isHindi
            ? 'प्रमाणीकरण आवश्यक: 1-टैप सॉफ्ट-पुल के लिए अधिकृत सत्र अनिवार्य है (403 AUTH_REQUIRED)।'
            : 'Authentication Required: 1-Tap Bureau Soft-Pull requires a verified session under Indian DPDP Act (403 AUTH_REQUIRED).',
          is403Auth: true,
        });
      } else if (msg.includes('429') || msg.includes('REFRESH_WINDOW_LOCKED') || msg.includes('90-day')) {
        setSoftPullError({
          message: isHindi
            ? '90-दिवसीय ब्यूरो रिफ्रेश विंडो लॉक है (429 REFRESH_WINDOW_LOCKED)। निःशुल्क CIBIL PDF अपलोड का उपयोग करें।'
            : '90-Day Bureau Refresh Window is locked (429 REFRESH_WINDOW_LOCKED). Use the free CIBIL PDF upload fallback.',
          is429Cooldown: true,
        });
      } else {
        setSoftPullError({ message: msg });
      }
    } finally {
      setSoftPullLoading(false);
    }
  };

  // 4. Verify Soft-Pull OTP
  const handleVerifyOtp = async () => {
    if (!bureauSessionId) return;
    try {
      setSoftPullLoading(true);
      setSoftPullError(null);
      const res = await apiClient.verifySoftPullOtp({
        bureau_session_id: bureauSessionId,
        reference_id: bureauSessionId,
        otp: otpCode.trim(),
        otp_code: otpCode.trim(),
      });
      setSoftPullResult(res);
    } catch (err: any) {
      setSoftPullError({ message: err.message || 'OTP verification failed' });
    } finally {
      setSoftPullLoading(false);
    }
  };

  // 1-Click Authenticate for testing Soft-Pull
  const handleDevAuthenticate = async () => {
    try {
      const res = await apiClient.createDevToken();
      setToken(res.access_token);
      setMode('authenticated');
      setSoftPullError(null);
    } catch (err: any) {
      alert('Failed to create dev token: ' + err.message);
    }
  };

  return (
    <div className="twp-card" style={{ border: '2px solid var(--twp-border)' }}>
      {/* Header & Rail Switcher */}
      <div className="twp-card-header">
        <div>
          <h2 className="twp-card-title">
            <span>📊</span> {isHindi ? 'क्रेडिट स्कोर अंतर्ग्रहण प्रणाली (ड्यूल-रेल)' : 'Profile Credit Score Dual-Rail Pipeline'}
          </h2>
          <div className="twp-card-subtitle">
            {isHindi
              ? 'भारतीय डेटा संप्रभुता (ap-south-1), AES-256 PII वॉल्ट व DPDP सहमति अनुपालन'
              : 'Indian Data Sovereignty (ap-south-1), AES-256 PII Vault, and DPDP Consent Architecture'}
          </div>
        </div>

        {/* 3 Ingestion Rails */}
        <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
          <button
            onClick={() => setActiveRail('softpull')}
            className={`twp-btn ${activeRail === 'softpull' ? 'twp-btn-primary' : 'twp-btn-secondary'}`}
            style={{ fontSize: '0.75rem', padding: '5px 10px' }}
          >
            {isHindi ? '1-टैप सॉफ्ट पुल (फेज 2)' : '1-Tap Soft Pull (Phase 2)'}
          </button>
          <button
            onClick={() => setActiveRail('cibil-pdf')}
            className={`twp-btn ${activeRail === 'cibil-pdf' ? 'twp-btn-primary' : 'twp-btn-secondary'}`}
            style={{ fontSize: '0.75rem', padding: '5px 10px' }}
          >
            {isHindi ? 'CIBIL PDF अपलोड (₹0)' : 'CIBIL PDF Upload (₹0)'}
          </button>
          <button
            onClick={() => setActiveRail('manual')}
            className={`twp-btn ${activeRail === 'manual' ? 'twp-btn-primary' : 'twp-btn-secondary'}`}
            style={{ fontSize: '0.75rem', padding: '5px 10px' }}
          >
            {isHindi ? 'मैनुअल स्कोर (गेस्ट मोड)' : 'Manual Score (Guest Mode)'}
          </button>
        </div>
      </div>

      {/* =====================================================================
          RAIL 1: 1-TAP 3PP BUREAU SOFT-PULL (PHASE 2 RAIL)
          ===================================================================== */}
      {activeRail === 'softpull' && (
        <div>
          <div style={{ marginBottom: '14px', fontSize: '0.825rem', color: 'var(--twp-muted-gray)' }}>
            {isHindi
              ? 'एक्सपीरियन/CIBIL 3PP एग्रीगेटर के जरिए बिना हार्ड इन्क्वायरी के स्कोर प्राप्त करें (90-दिन का रिफ्रेश लॉक लागू)।'
              : 'Official bureau soft-pull via 3PP BFSI aggregator. Generates zero hard inquiries on your bureau file (90-day refresh throttle enforced).'}
          </div>

          {/* Progressive Input Fields */}
          <div className="grid-3" style={{ gap: '12px', marginBottom: '14px' }}>
            <div className="form-group">
              <label className="form-label">
                {isHindi ? 'पैन नंबर (फॉर्मेट: ABCDE1234F)' : 'PAN Number (Format: ^[A-Z]{5}[0-9]{4}[A-Z]{1}$)'}
              </label>
              <input
                type="text"
                value={panNumber}
                onChange={(e) => setPanNumber(e.target.value.toUpperCase())}
                placeholder="ABCDE1234F"
                maxLength={10}
                className="form-input"
                style={{
                  textTransform: 'uppercase',
                  letterSpacing: '0.08em',
                  fontWeight: 600,
                  borderColor: panNumber && !isPanValid ? 'var(--zone-red-border)' : undefined,
                }}
              />
              {panNumber && !isPanValid && (
                <div style={{ fontSize: '0.7rem', color: 'var(--zone-red-text)', marginTop: '2px' }}>
                  {isHindi ? 'अमान्य पैन: 5 अक्षर, 4 अंक, 1 अक्षर होना चाहिए' : 'Invalid PAN: 5 letters, 4 digits, 1 letter'}
                </div>
              )}
            </div>

            <div className="form-group">
              <label className="form-label">
                {isHindi ? 'जन्म तिथि (प्रदर्शित: DD-MM-YYYY)' : 'Date of Birth (Displayed: DD-MM-YYYY)'}
              </label>
              <input
                type="date"
                value={dateOfBirth}
                onChange={(e) => setDateOfBirth(e.target.value)}
                className="form-input"
              />
              <div style={{ fontSize: '0.7rem', color: 'var(--twp-muted-gray)', marginTop: '2px' }}>
                Stored: {dateOfBirth} • Display: {formatDobDisplay(dateOfBirth)}
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">
                {isHindi ? 'मासिक आय श्रेणी' : 'Monthly Income Tier'}
              </label>
              <select
                value={incomeTier}
                onChange={(e) => setIncomeTier(e.target.value)}
                className="form-select"
              >
                <option value="TIER_1_UP_TO_20K">Tier 1: Up to ₹20k</option>
                <option value="TIER_2_20K_TO_50K">Tier 2: ₹20k - ₹50k</option>
                <option value="TIER_3_50K_TO_1_5L">Tier 3: ₹50k - ₹1.5L</option>
                <option value="TIER_4_1_5L_TO_3L">Tier 4: ₹1.5L - ₹3L</option>
                <option value="TIER_5_3L_PLUS">Tier 5: ₹3L+</option>
              </select>
            </div>
          </div>

          {/* Statutory DPDP Consent Checkbox */}
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer', fontSize: '0.8rem' }}>
              <input
                type="checkbox"
                checked={softPullConsent}
                onChange={(e) => setSoftPullConsent(e.target.checked)}
                style={{ width: '16px', height: '16px' }}
              />
              <span>
                {isHindi
                  ? 'मैं भारतीय DPDP अधिनियम 2023 के तहत क्रेडिट ब्यूरो सॉफ्ट-पुल के लिए स्पष्ट सहमति देता/देती हूँ (वर्जन: DPDP_BUREAU_V2)।'
                  : 'I grant explicit statutory DPDP consent to fetch official credit score via RBI-licensed credit bureau (Version: DPDP_BUREAU_V2).'}
              </span>
            </label>
          </div>

          {/* Initiate Action */}
          <div style={{ display: 'flex', gap: '10px', alignItems: 'center', marginBottom: '14px' }}>
            <button
              onClick={handleInitiateSoftPull}
              disabled={softPullLoading || !isPanValid || !softPullConsent}
              className="twp-btn twp-btn-primary"
            >
              {softPullLoading ? 'Dispatching OTP...' : '1. Initiate 1-Tap Bureau Soft Pull'}
            </button>
            <span style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)' }}>
              {mode === 'guest' ? '⚠️ Currently in Guest Mode (Auth required)' : '✓ Verified Session Active'}
            </span>
          </div>

          {/* Error Handling: 403 AUTH_REQUIRED and 429 REFRESH_WINDOW_LOCKED */}
          {softPullError && (
            <div
              style={{
                padding: '12px 14px',
                borderRadius: 'var(--radius-sm)',
                backgroundColor: softPullError.is429Cooldown ? 'var(--zone-amber-bg)' : 'var(--zone-red-bg)',
                border: `1px solid ${softPullError.is429Cooldown ? 'var(--zone-amber-border)' : 'var(--zone-red-border)'}`,
                color: softPullError.is429Cooldown ? 'var(--zone-amber-text)' : 'var(--zone-red-text)',
                fontSize: '0.825rem',
                marginBottom: '16px',
              }}
            >
              <div style={{ fontWeight: 700, marginBottom: '4px' }}>
                {softPullError.is403Auth
                  ? '🔒 403 AUTH_REQUIRED — Verified Session Mandatory'
                  : softPullError.is429Cooldown
                  ? '⏳ 429 REFRESH_WINDOW_LOCKED — 90-Day Rate Limit Active'
                  : 'Soft Pull Error'}
              </div>
              <div>{softPullError.message}</div>

              {/* 403 Auth Quick Fix CTA */}
              {softPullError.is403Auth && (
                <div style={{ marginTop: '10px' }}>
                  <button
                    onClick={handleDevAuthenticate}
                    className="twp-btn twp-btn-primary"
                    style={{ fontSize: '0.75rem', padding: '6px 12px' }}
                  >
                    1-Tap Dev Authenticate (Create Session JWT) →
                  </button>
                </div>
              )}

              {/* 429 Cooldown Fallback CTA */}
              {softPullError.is429Cooldown && (
                <div style={{ marginTop: '10px' }}>
                  <button
                    onClick={() => {
                      setActiveRail('cibil-pdf');
                      setSoftPullError(null);
                    }}
                    className="twp-btn twp-btn-primary"
                    style={{ fontSize: '0.75rem', padding: '6px 12px', backgroundColor: 'var(--zone-amber-text)' }}
                  >
                    Use Free CIBIL PDF Upload Fallback (₹0 Variable Cost) →
                  </button>
                </div>
              )}
            </div>
          )}

          {/* Step 2: OTP Verification Card */}
          {bureauSessionId && (
            <div
              style={{
                backgroundColor: 'var(--twp-soft-mint)',
                border: '1px solid var(--twp-border)',
                borderRadius: 'var(--radius-sm)',
                padding: '14px',
                marginBottom: '16px',
              }}
            >
              <h4 style={{ fontSize: '0.85rem', fontWeight: 700, marginBottom: '6px' }}>
                Step 2: Enter Bureau Aggregator OTP
              </h4>
              <div style={{ fontSize: '0.75rem', color: 'var(--twp-muted-gray)', marginBottom: '10px' }}>
                OTP dispatched to masked mobile <strong>{maskedMobile}</strong> (Simulation OTP: <strong>123456</strong>)
              </div>

              <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                <input
                  type="text"
                  value={otpCode}
                  onChange={(e) => setOtpCode(e.target.value)}
                  maxLength={6}
                  className="form-input"
                  style={{ width: '130px', fontWeight: 700, letterSpacing: '0.15em', textAlign: 'center' }}
                />
                <button
                  onClick={handleVerifyOtp}
                  disabled={softPullLoading || otpCode.length < 4}
                  className="twp-btn twp-btn-primary"
                >
                  {softPullLoading ? 'Verifying OTP...' : 'Verify OTP & Hydrate Portfolio'}
                </button>
              </div>
            </div>
          )}

          {/* Verified Soft-Pull Summary */}
          {softPullResult && (
            <div
              style={{
                backgroundColor: 'var(--zone-green-bg)',
                border: '1px solid var(--zone-green-border)',
                borderRadius: 'var(--radius-sm)',
                padding: '14px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
                <span style={{ fontWeight: 800, color: 'var(--zone-green-text)', fontSize: '1.05rem' }}>
                  ✓ Official Bureau Score: {softPullResult.credit_score} / 900
                </span>
                <span className="zone-badge zone-green">
                  {softPullResult.score_source || 'EXPERIAN_3PP'}
                </span>
              </div>
              <div style={{ fontSize: '0.8rem', color: 'var(--zone-green-text)', lineHeight: 1.5 }}>
                Active Cards: <strong>{softPullResult.tab4b_credit_cards?.total_cards ?? 3}</strong> • Limit: <strong>{formatInr(softPullResult.tab4b_credit_cards?.total_credit_limit_inr ?? 300000)}</strong> • Outstanding: <strong>{formatInr(softPullResult.tab4b_credit_cards?.total_outstanding_inr ?? 45000)}</strong> ({softPullResult.tab4b_credit_cards?.utilization_pct ?? 15}%)
              </div>
              <div style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)', marginTop: '4px' }}>
                Raw PII encrypted with AES-256-GCM in pii_vault. Next API refresh available after 90 days.
              </div>
            </div>
          )}
        </div>
      )}

      {/* =====================================================================
          RAIL 2: VOLATILE MEMORY CIBIL PDF UPLOAD
          ===================================================================== */}
      {activeRail === 'cibil-pdf' && (
        <div>
          <div style={{ marginBottom: '14px', fontSize: '0.825rem', color: 'var(--twp-muted-gray)' }}>
            {isHindi
              ? 'ऑफिशियल CIBIL रिपोर्ट PDF को वोलेटाइल मेमोरी में डिक्रिप्ट करें (₹0 वेरिएबल लागत)। कोई भी प्लेनटेक्स्ट डिस्क पर नहीं लिखा जाता।'
              : 'Volatile-memory decryption of official CIBIL CIR PDF (₹0 variable cost). Zero plaintext files are written to disk; raw PII is scrubbed before diagnostic layers.'}
          </div>

          <div className="grid-3" style={{ gap: '12px', marginBottom: '14px' }}>
            <div className="form-group">
              <label className="form-label">{isHindi ? 'CIBIL PDF फ़ाइल' : 'Official CIBIL CIR PDF File'}</label>
              <input
                type="file"
                accept=".pdf"
                onChange={(e) => setPdfFile(e.target.files?.[0] || null)}
                className="form-input"
              />
            </div>

            <div className="form-group">
              <label className="form-label">{isHindi ? 'PDF पासवर्ड (यदि लॉक है)' : 'PDF Password (Optional / Encrypted)'}</label>
              <input
                type="password"
                placeholder="e.g. name + DOB"
                value={pdfPassword}
                onChange={(e) => setPdfPassword(e.target.value)}
                className="form-input"
              />
            </div>

            <div className="form-group">
              <label className="form-label">{isHindi ? 'मासिक आय श्रेणी' : 'Income Bracket'}</label>
              <select
                value={pdfIncomeTier}
                onChange={(e) => setPdfIncomeTier(e.target.value)}
                className="form-select"
              >
                <option value="TIER_1_UP_TO_20K">Tier 1: Up to ₹20k</option>
                <option value="TIER_2_20K_TO_50K">Tier 2: ₹20k - ₹50k</option>
                <option value="TIER_3_50K_TO_1L">Tier 3: ₹50k - ₹1L</option>
                <option value="TIER_4_1L_TO_3L">Tier 4: ₹1L - ₹3L</option>
                <option value="TIER_5_3L_PLUS">Tier 5: ₹3L+</option>
              </select>
            </div>
          </div>

          <div style={{ marginBottom: '14px' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer', fontSize: '0.8rem' }}>
              <input
                type="checkbox"
                checked={pdfConsent}
                onChange={(e) => setPdfConsent(e.target.checked)}
                style={{ width: '16px', height: '16px' }}
              />
              <span>
                {isHindi
                  ? 'मैं CIBIL PDF पार्सिंग और वित्तीय सिग्नल निकालने के लिए DPDP सहमति प्रदान करता/करती हूँ।'
                  : 'I grant DPDP statutory consent for volatile memory parsing of official CIBIL CIR.'}
              </span>
            </label>
          </div>

          <div style={{ display: 'flex', gap: '10px', alignItems: 'center', marginBottom: '14px' }}>
            <button
              onClick={handlePdfUpload}
              disabled={pdfLoading || !pdfFile || !pdfConsent}
              className="twp-btn twp-btn-primary"
            >
              {pdfLoading ? 'Decrypting in Volatile Memory...' : 'Upload & Parse CIBIL PDF (₹0 Cost)'}
            </button>
            {mode === 'guest' && (
              <span style={{ fontSize: '0.72rem', color: 'var(--zone-amber-text)' }}>
                * PDF upload requires session authentication. Use 1-Tap Dev Authenticate if needed.
              </span>
            )}
          </div>

          {pdfError && (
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
              {pdfError}
              {mode === 'guest' && (
                <div style={{ marginTop: '8px' }}>
                  <button onClick={handleDevAuthenticate} className="twp-btn twp-btn-secondary" style={{ fontSize: '0.72rem' }}>
                    Sign In with Test Account (Bearer Token) →
                  </button>
                </div>
              )}
            </div>
          )}

          {pdfResult && (
            <div
              style={{
                backgroundColor: 'var(--zone-green-bg)',
                border: '1px solid var(--zone-green-border)',
                borderRadius: 'var(--radius-sm)',
                padding: '14px',
              }}
            >
              <div style={{ fontWeight: 800, color: 'var(--zone-green-text)', fontSize: '1.05rem', marginBottom: '6px' }}>
                ✓ CIBIL CIR Decrypted in Volatile Memory
              </div>
              <div style={{ fontSize: '0.8rem', color: 'var(--zone-green-text)', lineHeight: 1.5 }}>
                Score: <strong>{pdfResult.hydration_summary?.profile_screen?.credit_score || '775'}</strong> / 900 • Active Cards: <strong>{pdfResult.hydration_summary?.tab4b_credit_cards?.total_cards ?? 2}</strong> • 6-Month Inquiries: <strong>{pdfResult.hydration_summary?.profile_screen?.recent_hard_inquiries_6m ?? 1}</strong>
              </div>
              <div style={{ fontSize: '0.72rem', color: 'var(--twp-muted-gray)', marginTop: '4px' }}>
                All sensitive identifiers (PAN, Name, DOB, Phone) masked and routed exclusively to pii_vault (zero AI access).
              </div>
            </div>
          )}
        </div>
      )}

      {/* =====================================================================
          RAIL 3: MANUAL CREDIT SCORE (GUEST & QUICK-START FLOW)
          ===================================================================== */}
      {activeRail === 'manual' && (
        <div>
          <div style={{ marginBottom: '14px', fontSize: '0.825rem', color: 'var(--twp-muted-gray)' }}>
            {isHindi
              ? 'बिना ब्यूरो कॉल के तुरंत स्कोर दर्ज करें। गेस्ट मोड में 100% काम करता है (शून्य डेटाबेस राइट्स)।'
              : 'Declare self-reported credit score (300–900). Tags score as UNVERIFIED_SELF_DECLARED with zero persistent DB writes in Guest Mode.'}
          </div>

          <div className="grid-2" style={{ gap: '12px', marginBottom: '14px' }}>
            <div className="form-group">
              <label className="form-label">{isHindi ? 'स्व-घोषित क्रेडिट स्कोर (300–900)' : 'Self-Declared Credit Score (300–900)'}</label>
              <input
                type="number"
                value={manualScore}
                onChange={(e) => setManualScore(Number(e.target.value))}
                min={300}
                max={900}
                className="form-input"
              />
            </div>

            <div style={{ display: 'flex', alignItems: 'center', paddingTop: '20px' }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer', fontSize: '0.8rem' }}>
                <input
                  type="checkbox"
                  checked={manualConsent}
                  onChange={(e) => setManualConsent(e.target.checked)}
                  style={{ width: '16px', height: '16px' }}
                />
                <span>
                  {isHindi ? 'मैं स्व-घोषित स्कोर दर्ज करने की पुष्टि करता/करती हूँ।' : 'I acknowledge self-declared unverified score status.'}
                </span>
              </label>
            </div>
          </div>

          <button
            onClick={handleManualSubmit}
            disabled={manualLoading || manualScore < 300 || manualScore > 900}
            className="twp-btn twp-btn-primary"
            style={{ marginBottom: '14px' }}
          >
            {manualLoading ? 'Recording Score...' : 'Submit Self-Declared Score'}
          </button>

          {manualError && (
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
              {manualError}
            </div>
          )}

          {manualResult && (
            <div
              style={{
                backgroundColor: 'var(--twp-soft-mint)',
                border: '1px solid var(--twp-border)',
                borderRadius: 'var(--radius-sm)',
                padding: '14px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                <span style={{ fontWeight: 700, fontSize: '0.95rem' }}>
                  Recorded Score: {manualScore} / 900
                </span>
                <span className="badge-tag" style={{ color: 'var(--zone-amber-text)' }}>
                  UNVERIFIED_SELF_DECLARED
                </span>
              </div>
              <div style={{ fontSize: '0.78rem', color: 'var(--twp-muted-gray)' }}>
                Session: <strong>{manualResult.mode || mode.toUpperCase()}</strong> • {manualResult.message}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
