/**
 * The Wealth Project — Main Test Harness Application
 * Parent Legal Entity: J Qube Innovations Private Limited
 * Phase 2 & 3 QA Verification Matrix: TC-CC-001 through TC-CC-011
 */

import React, { useState } from 'react';
import { AppProvider, useApp } from './context/AppContext';
import { Navbar } from './components/Navbar';
import { Phase2QaCheckBar } from './components/Phase2QaCheckBar';
import { ApiInspector } from './components/ApiInspector';
import { Step0OnboardingGate } from './components/Step0OnboardingGate';
import { MadTrapCalculator } from './components/MadTrapCalculator';
import { UtilizationBoundaryLab } from './components/UtilizationBoundaryLab';
import { CreditScoreWidget } from './components/CreditScoreWidget';
import { HoldingsSpendForm } from './components/HoldingsSpendForm';
import { DiagnosticDashboard } from './components/DiagnosticDashboard';
import { CatalogSearchCard } from './components/CatalogSearchCard';

const TestHarnessDashboard: React.FC = () => {
  const { isPledgeAcknowledged, locale } = useApp();
  const isHindi = locale === 'hi';
  const [activeTab, setActiveTab] = useState<'all' | 'gate' | 'mad' | 'utilization' | 'score' | 'holdings' | 'analyze' | 'catalog'>('all');

  return (
    <div className="app-container">
      <Navbar />
      <Phase2QaCheckBar />

      <main className="main-content">
        {/* Module Filter Pills */}
        <div
          style={{
            display: 'flex',
            gap: '8px',
            marginBottom: '20px',
            overflowX: 'auto',
            paddingBottom: '4px',
          }}
        >
          <button
            onClick={() => setActiveTab('all')}
            className={`twp-btn ${activeTab === 'all' ? 'twp-btn-primary' : 'twp-btn-secondary'}`}
            style={{ fontSize: '0.8rem', padding: '6px 12px' }}
          >
            {isHindi ? 'सभी मॉड्यूल' : 'All Modules'}
          </button>
          <button
            onClick={() => setActiveTab('gate')}
            className={`twp-btn ${activeTab === 'gate' ? 'twp-btn-primary' : 'twp-btn-secondary'}`}
            style={{ fontSize: '0.8rem', padding: '6px 12px' }}
          >
            {isHindi ? 'स्टेप 0 गेट' : 'Step 0 Gate'} {isPledgeAcknowledged ? '✓' : '🔒'}
          </button>
          <button
            onClick={() => setActiveTab('mad')}
            className={`twp-btn ${activeTab === 'mad' ? 'twp-btn-primary' : 'twp-btn-secondary'}`}
            style={{ fontSize: '0.8rem', padding: '6px 12px' }}
          >
            {isHindi ? 'MAD कर्ज-जाल' : 'MAD Debt-Trap'}
          </button>
          <button
            onClick={() => setActiveTab('utilization')}
            className={`twp-btn ${activeTab === 'utilization' ? 'twp-btn-primary' : 'twp-btn-secondary'}`}
            style={{ fontSize: '0.8rem', padding: '6px 12px' }}
          >
            {isHindi ? '30%/50% यूटिलाइज़ेशन लैब' : '30%/50% Utilization Lab'}
          </button>
          <button
            onClick={() => setActiveTab('score')}
            className={`twp-btn ${activeTab === 'score' ? 'twp-btn-primary' : 'twp-btn-secondary'}`}
            style={{ fontSize: '0.8rem', padding: '6px 12px' }}
          >
            {isHindi ? 'क्रेडिट स्कोर' : 'Credit Score'}
          </button>
          <button
            onClick={() => setActiveTab('holdings')}
            className={`twp-btn ${activeTab === 'holdings' ? 'twp-btn-primary' : 'twp-btn-secondary'}`}
            style={{ fontSize: '0.8rem', padding: '6px 12px' }}
          >
            {isHindi ? 'होल्डिंग्स व खर्च' : 'User Holdings'}
          </button>
          <button
            onClick={() => setActiveTab('analyze')}
            className={`twp-btn ${activeTab === 'analyze' ? 'twp-btn-primary' : 'twp-btn-secondary'}`}
            style={{ fontSize: '0.8rem', padding: '6px 12px' }}
          >
            {isHindi ? 'Tab 4B विश्लेषण' : 'Tab 4B Analysis'}
          </button>
          <button
            onClick={() => setActiveTab('catalog')}
            className={`twp-btn ${activeTab === 'catalog' ? 'twp-btn-primary' : 'twp-btn-secondary'}`}
            style={{ fontSize: '0.8rem', padding: '6px 12px' }}
          >
            {isHindi ? 'कार्ड कैटलॉग' : 'Card Catalog'}
          </button>
        </div>

        {/* 1. Step 0 Onboarding Gate (Always Available to Review Conviction & Pledge) */}
        {(activeTab === 'all' || activeTab === 'gate') && <Step0OnboardingGate />}

        {/* 2. MAD Debt Trap Calculator Sandbox (POST /api/v1/credit-cards/calculators/mad-trap) */}
        {(activeTab === 'all' || activeTab === 'mad') && <MadTrapCalculator />}

        {/* 3. 30% / 50% Utilization & Card Closure Boundary Lab (TC-CC-002 & TC-CC-009) */}
        {(activeTab === 'all' || activeTab === 'utilization') && <UtilizationBoundaryLab />}

        {/* 4. Profile Credit Score Dual-Rail Ingestion */}
        {(activeTab === 'all' || activeTab === 'score') && <CreditScoreWidget />}

        {/* TC-CC-001 Gating Enforcement Banner for Downstream Portfolio Discovery */}
        {!isPledgeAcknowledged && (activeTab === 'all' || activeTab === 'holdings' || activeTab === 'analyze') && (
          <div
            style={{
              backgroundColor: 'var(--zone-amber-bg)',
              border: '2px dashed var(--zone-amber-border)',
              borderRadius: 'var(--radius-md)',
              padding: '24px',
              textAlign: 'center',
              marginBottom: '20px',
            }}
          >
            <div style={{ fontSize: '1.8rem', marginBottom: '8px' }}>🔒</div>
            <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--zone-amber-text)', marginBottom: '6px' }}>
              {isHindi ? 'TC-CC-001 गेटिंग: सैनिटी प्रतिज्ञा आवश्यक' : 'TC-CC-001 Progression Gated: Sanity Pledge Required'}
            </h3>
            <p style={{ fontSize: '0.85rem', color: '#92400E', maxWidth: '640px', margin: '0 auto 14px auto', lineHeight: 1.5 }}>
              {isHindi
                ? 'The Wealth Project के निष्पक्ष मानकों के तहत, पोर्टफोलियो अनुकूलन तब तक लॉक रहता है जब तक आप स्टेप 0 में 5 सैनिटी नियमों (TWP_30_50_V1) की प्रतिज्ञा स्वीकार नहीं करते।'
                : 'Under The Wealth Project fiduciary standard, downstream portfolio optimization and card recommendations remain locked until you review the conviction table and agree to the 5 Sanity Guardrails (TWP_30_50_V1) in Step 0 above.'}
            </p>
            <button
              onClick={() => {
                setActiveTab('gate');
                window.scrollTo({ top: 0, behavior: 'smooth' });
              }}
              className="twp-btn twp-btn-primary"
            >
              {isHindi ? 'स्टेप 0 देखें व प्रतिज्ञा स्वीकार करें →' : 'Review Step 0 & Accept Pledge →'}
            </button>
          </div>
        )}

        {/* 5. User Holdings & Spends (Unlocked only when pledge is acknowledged or on direct tab) */}
        {(activeTab === 'all' ? isPledgeAcknowledged : activeTab === 'holdings') && <HoldingsSpendForm />}

        {/* 6. Tab 4B Diagnostic Dashboard (Unlocked only when pledge is acknowledged or on direct tab) */}
        {(activeTab === 'all' ? isPledgeAcknowledged : activeTab === 'analyze') && (
          <DiagnosticDashboard onOpenMadCalculator={() => setActiveTab('mad')} />
        )}

        {/* 7. Card Catalog Matrix */}
        {(activeTab === 'all' || activeTab === 'catalog') && <CatalogSearchCard />}
      </main>

      <ApiInspector />
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <AppProvider>
      <TestHarnessDashboard />
    </AppProvider>
  );
};

export default App;
