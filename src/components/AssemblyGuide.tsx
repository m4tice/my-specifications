import React, { useEffect, useState } from 'react';
import { CheckCircle2, ExternalLink, Ruler, ShieldAlert } from 'lucide-react';
import {
  ASSEMBLY_STEPS,
  CLEARANCE_CHECKS,
  COMPONENTS,
  ComponentId,
  formatUsd,
  formatVnd,
  getBuildPriceSummary,
} from '../data/buildData';
import { ComponentPrice } from './ComponentPrice';

const STORAGE_KEY = 'tuan-pc-build-checklist-v1';

export const AssemblyGuide: React.FC = () => {
  const [checked, setChecked] = useState<Record<string, boolean>>(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      return saved ? (JSON.parse(saved) as Record<string, boolean>) : {};
    } catch {
      return {};
    }
  });

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(checked));
    } catch {
      // ignore storage errors in restricted environments
    }
  }, [checked]);

  const totalItems = ASSEMBLY_STEPS.reduce((acc, s) => acc + s.checklist.length, 0);
  const completedItems = Object.values(checked).filter(Boolean).length;

  const toggleItem = (key: string) => {
    setChecked((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  return (
    <div className="workspace full-width">
      <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
        {/* Progress & Clearance Summary */}
        <div className="steps-layout" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))' }}>
          <div className="card">
            <div className="card-header">
              <div>
                <h2 className="card-title">Beginner-Safe Build Progress</h2>
                <p className="card-subtitle">
                  Saved automatically in your browser as you assemble
                </p>
              </div>
              <span className="badge success">
                <CheckCircle2 size={12} /> {completedItems}/{totalItems}
              </span>
            </div>
            <div className="clearance-bar-track" style={{ height: 10 }}>
              <div
                className="clearance-bar-fill"
                style={{
                  width: `${Math.round((completedItems / totalItems) * 100)}%`,
                  background: 'var(--success)',
                }}
              />
            </div>
            <p style={{ fontSize: 12.5, color: 'var(--text-secondary)', margin: '10px 0 0' }}>
              Follow Steps 1–8 in exact order. Steps 1–3 happen <strong>outside the case</strong> on
              the motherboard box so you have full visibility and zero tight corners.
            </p>
          </div>

          <div className="card">
            <div className="card-header">
              <div>
                <h2 className="card-title">
                  <Ruler size={15} style={{ verticalAlign: 'middle', marginRight: 6 }} />
                  Verified Physical Clearances (Fractal North TG)
                </h2>
                <p className="card-subtitle">Checked against manufacturer specs</p>
              </div>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {CLEARANCE_CHECKS.map((c) => {
                const pct = Math.min(100, Math.round((c.installedMm / c.maxAllowedMm) * 100));
                return (
                  <div key={c.label}>
                    <div
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        fontSize: 12,
                        fontWeight: 600,
                      }}
                    >
                      <span>{c.label}</span>
                      <span
                        style={{
                          fontFamily: 'var(--font-mono)',
                          color: c.status === 'snug' ? 'var(--warning)' : 'var(--success)',
                        }}
                      >
                        {c.installedMm} / {c.maxAllowedMm} mm
                      </span>
                    </div>
                    <div className="clearance-bar-track">
                      <div
                        className="clearance-bar-fill"
                        style={{
                          width: `${pct}%`,
                          background: c.status === 'snug' ? 'var(--warning)' : 'var(--success)',
                        }}
                      />
                    </div>
                    <div style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>{c.note}</div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* 8-Step Assembly Cards */}
        <div>
          <h2 style={{ margin: '0 0 12px', fontSize: 18 }}>
            Step-by-Step Assembly &amp; Wiring Checklist
          </h2>
          <div className="steps-layout">
            {ASSEMBLY_STEPS.map((s) => {
              const allDone = s.checklist.every((_, idx) => checked[`${s.step}-${idx}`]);
              return (
                <article
                  key={s.step}
                  className={`step-card ${allDone ? 'completed' : ''}`}
                >
                  <div className="card-header" style={{ marginBottom: 0 }}>
                    <div>
                      <span
                        style={{
                          fontSize: 11,
                          fontFamily: 'var(--font-mono)',
                          color: 'var(--accent)',
                          fontWeight: 700,
                        }}
                      >
                        STEP {s.step} • {s.phase.toUpperCase()}
                      </span>
                      <h3 className="card-title" style={{ marginTop: 2 }}>
                        {s.title}
                      </h3>
                    </div>
                    {allDone && <span className="badge success">DONE</span>}
                  </div>

                  <p style={{ margin: 0, fontSize: 12.5, color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                    {s.summary}
                  </p>

                  <div style={{ display: 'flex', flexDirection: 'column', gap: 7 }}>
                    {s.checklist.map((item, idx) => {
                      const key = `${s.step}-${idx}`;
                      return (
                        <label key={key} className="checklist-item">
                          <input
                            type="checkbox"
                            checked={Boolean(checked[key])}
                            onChange={() => toggleItem(key)}
                          />
                          <span
                            style={{
                              textDecoration: checked[key] ? 'line-through' : 'none',
                              opacity: checked[key] ? 0.65 : 1,
                            }}
                          >
                            {item}
                          </span>
                        </label>
                      );
                    })}
                  </div>

                  <div className="callout danger" style={{ marginTop: 'auto' }}>
                    <ShieldAlert size={15} />
                    <div>
                      <strong>Safety:</strong> {s.safetyTip}
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        </div>

        {/* Full Component Specifications from specs.json */}
        <div>
          {(() => {
            const summary = getBuildPriceSummary();
            return (
              <div className="build-total-header">
                <h2 style={{ margin: 0, fontSize: 18 }}>
                  Component Specifications &amp; Official Manuals (from <code>specs.json</code>)
                </h2>
                <div className="build-total-banner">
                  <span className="build-total-label">Total PC Build</span>
                  <span className="build-total-vnd">{formatVnd(summary.totalPaidVnd)}</span>
                  <span className="build-total-usd">{formatUsd(summary.totalPaidVnd)} USD</span>
                  {summary.totalSavedVnd > 0 && (
                    <span className="price-pill price-pill--discount">
                      Saved {formatVnd(summary.totalSavedVnd)}
                    </span>
                  )}
                  {summary.estimatedCount > 0 && (
                    <span className="price-pill price-pill--estimated">
                      Incl. {summary.estimatedCount} est. SSDs
                    </span>
                  )}
                </div>
              </div>
            );
          })()}
          <div className="steps-layout">
            {(Object.keys(COMPONENTS) as ComponentId[]).map((id) => {
              const comp = COMPONENTS[id];
              return (
                <div key={id} className="card">
                  <div className="card-header">
                    <div>
                      <h3 className="card-title">{comp.name}</h3>
                      <p className="card-subtitle">{comp.category}</p>
                    </div>
                    <span className="badge standard">{comp.powerDraw}</span>
                  </div>
                  <ComponentPrice pricing={comp.pricing} variant="card" />
                  <div className="kv-list">
                    <div className="kv-row">
                      <span className="kv-label">Dimensions</span>
                      <span className="kv-value">{comp.dimensionsMm}</span>
                    </div>
                    {comp.keySpecs.map((kv) => (
                      <div key={kv.label} className="kv-row">
                        <span className="kv-label">{kv.label}</span>
                        <span className="kv-value">{kv.value}</span>
                      </div>
                    ))}
                  </div>
                  <div style={{ marginTop: 10, fontSize: 12 }}>
                    <a href={comp.manualUrl} target="_blank" rel="noreferrer">
                      {comp.manualLabel}{' '}
                      <ExternalLink size={12} style={{ verticalAlign: 'middle' }} />
                    </a>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
};
