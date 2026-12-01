/**
 * The Wealth Project — Compliance & Post-LLM Linter Verification Strip
 * Parent Legal Entity: J Qube Innovations Private Limited
 * Module: Tab 4B Spend & Earn Intelligence (Sections 5.2, 9.3, 11)
 * Verification: Zero PII Leaks, Catalog Grounding, 30%/50% Guardrail Compliance & Sub-2,500ms SLA
 */

import React from 'react';
import { ComplianceVerificationData } from '../api/types';

export interface ComplianceVerificationStripProps {
  latencyMs?: number | null;
  compliance?: ComplianceVerificationData;
  linterWarnings?: string[];
  isHindi?: boolean;
}

export const ComplianceVerificationStrip: React.FC<ComplianceVerificationStripProps> = ({
  latencyMs = null,
  compliance = {
    zero_pii_leaks: true,
    catalog_grounded_ids: true,
    utilization_guardrail_compliant: true,
    linter_warnings: [],
  },
  linterWarnings = [],
  isHindi = false,
}) => {
  const isSlaPass = latencyMs === null || latencyMs <= 2500;
  const isZeroPii = compliance?.zero_pii_leaks ?? true;
  const isCatalogGrounded = compliance?.catalog_grounded_ids ?? true;
  const isGuardrailCompliant = compliance?.utilization_guardrail_compliant ?? true;
  const allWarnings = [...(compliance?.linter_warnings || []), ...linterWarnings];

  return (
    <div
      style={{
        backgroundColor: '#FFFFFF',
        border: '1.5px solid var(--twp-border)',
        borderRadius: 'var(--radius-md)',
        padding: '14px 18px',
        boxShadow: '0 1px 3px rgba(0,0,0,0.05)',
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '10px' }}>
        {/* Left: Trust & Title */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <span
            style={{
              fontSize: '0.72rem',
              fontWeight: 800,
              backgroundColor: '#DCFCE7',
              color: '#0A382C',
              border: '1px solid #86EFAC',
              padding: '3px 8px',
              borderRadius: '999px',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '4px',
            }}
          >
            🛡️ {isHindi ? '₹0 कमीशन निष्पक्ष मानक' : '₹0 Commission Unbiased Guidance'}
          </span>
          <span style={{ fontSize: '0.82rem', fontWeight: 700, color: 'var(--twp-dark-slate)' }}>
            {isHindi ? 'नियम व लिंटर अनुपालन सत्यापन:' : 'Regulatory & Post-LLM Linter Verification:'}
          </span>
        </div>

        {/* Right: Round-trip Latency & 2,500ms SLA indicator */}
        {latencyMs !== null && (
          <div>
            <span
              style={{
                fontSize: '0.75rem',
                fontWeight: 700,
                padding: '3px 10px',
                borderRadius: '4px',
                backgroundColor: isSlaPass ? '#DCFCE7' : '#FEE2E2',
                color: isSlaPass ? '#0A382C' : '#B91C1C',
                border: `1px solid ${isSlaPass ? '#86EFAC' : '#FCA5A5'}`,
              }}
            >
              Diagnostic SLA: {latencyMs}ms {isSlaPass ? '✓ PASS (≤ 2,500ms)' : '⚠️ SLA BREACH'}
            </span>
          </div>
        )}
      </div>

      {/* 3 Core Verification Badges */}
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
          gap: '10px',
          marginTop: '12px',
        }}
      >
        {/* Badge 1: Zero PII Leaks */}
        <div
          style={{
            backgroundColor: isZeroPii ? '#F0FDF4' : '#FEF2F2',
            border: `1px solid ${isZeroPii ? '#86EFAC' : '#FCA5A5'}`,
            borderRadius: '4px',
            padding: '8px 12px',
            fontSize: '0.76rem',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <span style={{ fontSize: '1rem' }}>{isZeroPii ? '🔒' : '⚠️'}</span>
          <div>
            <strong style={{ color: isZeroPii ? '#0A382C' : '#B91C1C' }}>
              {isHindi ? 'ज़ीरो PII लीक (सत्यापित)' : 'Zero PII Leaks (Verified)'}
            </strong>
            <div style={{ fontSize: '0.7rem', color: isZeroPii ? '#166534' : '#991B1B' }}>
              {isZeroPii
                ? (isHindi ? 'PAN, मोबाइल, ईमेल या कार्ड नंबर सुरक्षित' : 'Zero PAN, phone, email, or card digits exposed')
                : (isHindi ? 'संभावित PII रिसाव का पता चला' : 'Potential PII exposure detected in output')}
            </div>
          </div>
        </div>

        {/* Badge 2: Catalog Grounding */}
        <div
          style={{
            backgroundColor: isCatalogGrounded ? '#F0FDF4' : '#FEF2F2',
            border: `1px solid ${isCatalogGrounded ? '#86EFAC' : '#FCA5A5'}`,
            borderRadius: '4px',
            padding: '8px 12px',
            fontSize: '0.76rem',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <span style={{ fontSize: '1rem' }}>{isCatalogGrounded ? '✅' : '❌'}</span>
          <div>
            <strong style={{ color: isCatalogGrounded ? '#0A382C' : '#B91C1C' }}>
              {isHindi ? 'कैटलॉग-ग्राउंडेड कार्ड आईडी' : 'Catalog-Grounded Card IDs'}
            </strong>
            <div style={{ fontSize: '0.7rem', color: isCatalogGrounded ? '#166534' : '#991B1B' }}>
              {isCatalogGrounded
                ? (isHindi ? 'शून्य काल्पनिक या फर्जी कार्ड सिफारिशें' : 'All recommended card IDs ground in catalog')
                : (isHindi ? 'अपुष्ट या काल्पनिक कार्ड पाए गए' : 'Unverified or hallucinated card IDs found')}
            </div>
          </div>
        </div>

        {/* Badge 3: Utilization Guardrail Compliance */}
        <div
          style={{
            backgroundColor: isGuardrailCompliant ? '#F0FDF4' : '#FEF2F2',
            border: `1px solid ${isGuardrailCompliant ? '#86EFAC' : '#FCA5A5'}`,
            borderRadius: '4px',
            padding: '8px 12px',
            fontSize: '0.76rem',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <span style={{ fontSize: '1rem' }}>{isGuardrailCompliant ? '⚖️' : '⚠️'}</span>
          <div>
            <strong style={{ color: isGuardrailCompliant ? '#0A382C' : '#B91C1C' }}>
              {isHindi ? '30%/50% गार्डरेल अनुपालन' : '30%/50% Guardrail Compliant'}
            </strong>
            <div style={{ fontSize: '0.7rem', color: isGuardrailCompliant ? '#166534' : '#991B1B' }}>
              {isGuardrailCompliant
                ? (isHindi ? '30% लक्ष्य व 50% सीमा के सख्त नियमों का पालन' : 'Matches 30.0% target & 50.0% ceiling rules')
                : (isHindi ? 'गार्डरेल सीमा में विसंगति पाई गई' : 'Breaches strict 30%/50% mathematical rules')}
            </div>
          </div>
        </div>
      </div>

      {/* Surface Backend Linter Warnings if present */}
      {allWarnings.length > 0 && (
        <div
          style={{
            marginTop: '10px',
            backgroundColor: '#FFFBEB',
            border: '1px solid #FCD34D',
            borderRadius: '4px',
            padding: '8px 12px',
            fontSize: '0.75rem',
            color: '#92400E',
          }}
        >
          <strong>⚠️ {isHindi ? 'लिंटर चेतावनी:' : 'Linter Warnings:'}</strong>
          <ul style={{ margin: '4px 0 0 16px', padding: 0 }}>
            {allWarnings.map((w, idx) => (
              <li key={idx}>{w}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};
