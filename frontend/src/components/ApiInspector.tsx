/**
 * The Wealth Project — Collapsible API & Latency Inspector Drawer
 * Parent Legal Entity: J Qube Innovations Private Limited
 */

import React, { useState } from 'react';
import { useApp } from '../context/AppContext';

export const ApiInspector: React.FC = () => {
  const { logs, clearLogs, isInspectorOpen, setIsInspectorOpen } = useApp();
  const [selectedLogId, setSelectedLogId] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const selectedLog = logs.find((l) => l.id === selectedLogId) || logs[0] || null;

  const copyToClipboard = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1500);
  };

  if (!isInspectorOpen) {
    return (
      <button
        onClick={() => setIsInspectorOpen(true)}
        style={{
          position: 'fixed',
          bottom: '16px',
          right: '16px',
          zIndex: 999,
          backgroundColor: '#1E293B',
          color: '#F8FAFC',
          border: '1px solid #475569',
          borderRadius: '9999px',
          padding: '10px 18px',
          fontSize: '0.875rem',
          fontWeight: 600,
          cursor: 'pointer',
          boxShadow: 'var(--shadow-lg)',
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
        }}
      >
        <span style={{ fontSize: '1.1rem' }}>⚡</span>
        API & Latency Inspector ({logs.length})
      </button>
    );
  }

  return (
    <div
      style={{
        position: 'fixed',
        bottom: 0,
        left: 0,
        right: 0,
        height: '420px',
        backgroundColor: '#0F172A',
        color: '#F8FAFC',
        borderTop: '2px solid var(--twp-gold)',
        boxShadow: '0 -10px 25px -5px rgba(0,0,0,0.4)',
        zIndex: 1000,
        display: 'flex',
        flexDirection: 'column',
      }}
    >
      {/* Drawer Header */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          padding: '10px 18px',
          backgroundColor: '#1E293B',
          borderBottom: '1px solid #334155',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <span style={{ fontSize: '1.2rem', color: 'var(--twp-gold)' }}>⚡</span>
          <span style={{ fontWeight: 700, fontSize: '0.95rem', letterSpacing: '0.02em' }}>
            API & SLA Latency Inspector
          </span>
          <span
            style={{
              fontSize: '0.75rem',
              backgroundColor: '#334155',
              padding: '2px 8px',
              borderRadius: '4px',
            }}
          >
            SLA Threshold: 2,500ms
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <button
            onClick={clearLogs}
            style={{
              background: 'transparent',
              border: '1px solid #475569',
              color: '#94A3B8',
              padding: '4px 10px',
              borderRadius: '4px',
              cursor: 'pointer',
              fontSize: '0.75rem',
            }}
          >
            Clear ({logs.length})
          </button>
          <button
            onClick={() => setIsInspectorOpen(false)}
            style={{
              background: 'transparent',
              border: 'none',
              color: '#94A3B8',
              cursor: 'pointer',
              fontSize: '1.1rem',
              padding: '2px 8px',
            }}
          >
            ✕
          </button>
        </div>
      </div>

      {/* Drawer Content */}
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
        {/* Left List of Requests */}
        <div
          style={{
            width: '380px',
            borderRight: '1px solid #334155',
            overflowY: 'auto',
            backgroundColor: '#0F172A',
          }}
        >
          {logs.length === 0 ? (
            <div style={{ padding: '24px', textAlign: 'center', color: '#64748B', fontSize: '0.85rem' }}>
              No API requests dispatched yet. Fire an endpoint above!
            </div>
          ) : (
            logs.map((log) => {
              const isSelected = selectedLog?.id === log.id;
              const isError = log.status >= 400 || log.status === 0;

              return (
                <div
                  key={log.id}
                  onClick={() => setSelectedLogId(log.id)}
                  style={{
                    padding: '10px 14px',
                    borderBottom: '1px solid #1E293B',
                    cursor: 'pointer',
                    backgroundColor: isSelected ? '#1E293B' : 'transparent',
                    borderLeft: isSelected ? '4px solid var(--twp-gold)' : '4px solid transparent',
                    transition: 'all 0.15s ease',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '4px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <span
                        style={{
                          fontSize: '0.7rem',
                          fontWeight: 700,
                          padding: '2px 4px',
                          borderRadius: '3px',
                          backgroundColor:
                            log.method === 'GET'
                              ? '#0284C7'
                              : log.method === 'POST'
                              ? '#059669'
                              : '#7C3AED',
                          color: '#FFFFFF',
                        }}
                      >
                        {log.method}
                      </span>
                      <span
                        style={{
                          fontSize: '0.75rem',
                          fontWeight: 600,
                          color: isError ? '#F87171' : '#34D399',
                        }}
                      >
                        {log.status === 0 ? 'ERR' : log.status}
                      </span>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <span
                        style={{
                          fontSize: '0.75rem',
                          fontWeight: 600,
                          color: log.isSlaExceeded ? '#EF4444' : '#94A3B8',
                          backgroundColor: log.isSlaExceeded ? 'rgba(239, 68, 68, 0.2)' : 'transparent',
                          padding: log.isSlaExceeded ? '1px 4px' : '0',
                          borderRadius: '3px',
                        }}
                      >
                        {log.durationMs}ms {log.isSlaExceeded ? '⚠️ SLA BREACH' : ''}
                      </span>
                    </div>
                  </div>

                  <div
                    style={{
                      fontSize: '0.78rem',
                      fontFamily: 'var(--font-mono)',
                      color: '#E2E8F0',
                      whiteSpace: 'nowrap',
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                    }}
                    title={log.url}
                  >
                    {log.url.replace(/^http:\/\/[^/]+/, '')}
                  </div>
                  <div style={{ fontSize: '0.7rem', color: '#64748B', marginTop: '2px' }}>
                    {log.timestamp}
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Right Details Panel */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '16px', backgroundColor: '#0B1120' }}>
          {selectedLog ? (
            <div>
              <div
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  marginBottom: '14px',
                  paddingBottom: '10px',
                  borderBottom: '1px solid #1E293B',
                }}
              >
                <div>
                  <span style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--twp-gold)' }}>
                    {selectedLog.method}
                  </span>{' '}
                  <span style={{ fontSize: '0.85rem', fontFamily: 'var(--font-mono)', color: '#F1F5F9' }}>
                    {selectedLog.url}
                  </span>
                </div>

                <div style={{ display: 'flex', gap: '10px', alignItems: 'center' }}>
                  <span
                    style={{
                      fontSize: '0.8rem',
                      padding: '2px 8px',
                      borderRadius: '4px',
                      backgroundColor: selectedLog.isSlaExceeded ? 'var(--zone-red-bg)' : 'var(--zone-green-bg)',
                      color: selectedLog.isSlaExceeded ? 'var(--zone-red-text)' : 'var(--zone-green-text)',
                      fontWeight: 600,
                    }}
                  >
                    Latency: {selectedLog.durationMs}ms {selectedLog.isSlaExceeded ? '(> 2,500ms SLA)' : '(Within SLA)'}
                  </span>

                  <button
                    onClick={() =>
                      copyToClipboard(
                        JSON.stringify(
                          {
                            url: selectedLog.url,
                            status: selectedLog.status,
                            latencyMs: selectedLog.durationMs,
                            requestHeaders: selectedLog.requestHeaders,
                            requestBody: selectedLog.requestBody,
                            responseBody: selectedLog.responseBody,
                          },
                          null,
                          2
                        ),
                        'all'
                      )
                    }
                    style={{
                      background: '#1E293B',
                      border: '1px solid #475569',
                      color: '#F8FAFC',
                      padding: '4px 10px',
                      borderRadius: '4px',
                      cursor: 'pointer',
                      fontSize: '0.75rem',
                    }}
                  >
                    {copiedId === 'all' ? 'Copied!' : 'Copy Full Trace'}
                  </button>
                </div>
              </div>

              {/* Grid: Request vs Response */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
                {/* Request Side */}
                <div>
                  <h4 style={{ fontSize: '0.78rem', color: '#94A3B8', textTransform: 'uppercase', marginBottom: '6px' }}>
                    Request Headers
                  </h4>
                  <pre
                    style={{
                      backgroundColor: '#1E293B',
                      padding: '10px',
                      borderRadius: '6px',
                      fontFamily: 'var(--font-mono)',
                      fontSize: '0.75rem',
                      color: '#CBD5E1',
                      overflowX: 'auto',
                      maxHeight: '120px',
                      marginBottom: '10px',
                    }}
                  >
                    {JSON.stringify(selectedLog.requestHeaders, null, 2)}
                  </pre>

                  <h4 style={{ fontSize: '0.78rem', color: '#94A3B8', textTransform: 'uppercase', marginBottom: '6px' }}>
                    Request Payload
                  </h4>
                  <pre
                    style={{
                      backgroundColor: '#1E293B',
                      padding: '10px',
                      borderRadius: '6px',
                      fontFamily: 'var(--font-mono)',
                      fontSize: '0.75rem',
                      color: '#CBD5E1',
                      overflowX: 'auto',
                      maxHeight: '180px',
                    }}
                  >
                    {selectedLog.requestBody ? JSON.stringify(selectedLog.requestBody, null, 2) : '(No Body)'}
                  </pre>
                </div>

                {/* Response Side */}
                <div>
                  <h4 style={{ fontSize: '0.78rem', color: '#94A3B8', textTransform: 'uppercase', marginBottom: '6px' }}>
                    Response Payload (Status {selectedLog.status})
                  </h4>
                  <pre
                    style={{
                      backgroundColor: '#1E293B',
                      padding: '10px',
                      borderRadius: '6px',
                      fontFamily: 'var(--font-mono)',
                      fontSize: '0.75rem',
                      color: '#A7F3D0',
                      overflowX: 'auto',
                      maxHeight: '310px',
                    }}
                  >
                    {JSON.stringify(selectedLog.responseBody, null, 2)}
                  </pre>
                </div>
              </div>
            </div>
          ) : (
            <div style={{ color: '#64748B', textAlign: 'center', padding: '40px' }}>
              Select a request from the list to view headers and JSON payload.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
