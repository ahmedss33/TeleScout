import React, { useState } from 'react';
import axios from 'axios';
import { Shield, Key, Phone, ArrowRight, Loader2, ExternalLink, Eye, EyeOff, Check } from 'lucide-react';
import './Setup.css';

const API = 'http://localhost:8000/api';

export default function Setup({ onComplete }) {
    const [step, setStep] = useState(1);
    const [apiId, setApiId] = useState('');
    const [apiHash, setApiHash] = useState('');
    const [phone, setPhone] = useState('');
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState('');
    const [showHash, setShowHash] = useState(false);

    const handleSave = async () => {
        if (!apiId || !apiHash || !phone) {
            setError('Telegram API ID, Hash, and Phone Number are required.');
            return;
        }
        setSaving(true);
        setError('');
        try {
            await axios.post(`${API}/setup`, {
                telegram_api_id: apiId,
                telegram_api_hash: apiHash,
                phone_number: phone,
            });
            if (onComplete) onComplete();
        } catch (e) {
            setError('Failed to save. Is the backend running?');
        }
        setSaving(false);
    };

    const progressPercent = step === 1 ? 50 : 100;

    return (
        <div className="setup-page">
            <div className="setup-card glass-panel animate-slide-up">
                {/* Logo */}
                <div className="setup-logo">
                    <div className="logo-circle">
                        <Shield size={28} />
                    </div>
                    <h1>TeleScout</h1>
                    <p className="setup-subtitle">First-time setup — takes 2 minutes</p>
                </div>

                {/* Progress bar */}
                <div className="progress-track">
                    <div className="progress-fill" style={{ width: `${progressPercent}%` }} />
                    <div className="progress-steps">
                        {[
                            { n: 1, label: 'Credentials' },
                            { n: 2, label: 'Done' },
                        ].map(s => (
                            <div key={s.n} className={`progress-marker ${step >= s.n ? 'reached' : ''} ${step === s.n ? 'current' : ''}`}>
                                <span className="marker-dot">
                                    {step > s.n ? <Check size={12} /> : s.n}
                                </span>
                                <span className="marker-label">{s.label}</span>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Step 1: Telegram */}
                {step === 1 && (
                    <div className="step-content animate-slide-up">
                        <h2><Key size={18} /> Telegram API Credentials</h2>
                        <p className="step-help">
                            Get these from{' '}
                            <a href="https://my.telegram.org/apps" target="_blank" rel="noreferrer">
                                my.telegram.org/apps <ExternalLink size={11} />
                            </a>
                        </p>

                        <div className="field">
                            <label>API ID</label>
                            <input
                                type="text" value={apiId}
                                onChange={e => setApiId(e.target.value)}
                                placeholder="e.g. 12345678"
                                autoFocus
                            />
                        </div>
                        <div className="field">
                            <label>API Hash</label>
                            <div className="field-with-toggle">
                                <input
                                    type={showHash ? 'text' : 'password'}
                                    value={apiHash}
                                    onChange={e => setApiHash(e.target.value)}
                                    placeholder="e.g. a1b2c3d4e5f6..."
                                />
                                <button className="field-toggle" onClick={() => setShowHash(!showHash)}>
                                    {showHash ? <EyeOff size={15} /> : <Eye size={15} />}
                                </button>
                            </div>
                        </div>
                        <div className="field">
                            <label><Phone size={13} /> Phone Number</label>
                            <input
                                type="text" value={phone}
                                onChange={e => setPhone(e.target.value)}
                                placeholder="+1234567890"
                            />
                        </div>

                        {error && <p className="setup-error">{error}</p>}

                        <button
                            className="setup-btn primary"
                            onClick={handleSave}
                            disabled={!apiId || !apiHash || !phone || saving}
                        >
                            {saving ? <Loader2 size={15} className="spinning" /> : null}
                            {saving ? 'Saving...' : 'Save & Continue'} <ArrowRight size={15} />
                        </button>
                    </div>
                )}

                {/* Step 2: Done */}
                {step === 2 && (
                    <div className="step-content done-content animate-slide-up">
                        <div className="done-check">
                            <div className="check-circle">
                                <Check size={32} />
                            </div>
                        </div>
                        <h2>You're all set!</h2>
                        <p>Credentials saved to <code>.env</code> (gitignored & safe).</p>
                        <div className="tip-note">
                            <span>🔄</span> Restart the server to connect to Telegram:
                        </div>
                        <code className="cmd-block">python start.py</code>
                        <p className="step-help">Then click "Run Pipeline" to start scanning your groups.</p>
                    </div>
                )}
            </div>
        </div>
    );
}
