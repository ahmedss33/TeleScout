import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Save, Loader2, Plus, Minus, X, Zap, Briefcase, Search, ChevronDown, Download, Upload, Settings as SettingsIcon, Trash2, RotateCcw } from 'lucide-react';
import { useToast } from '../App';
import './Settings.css';

const API = 'http://localhost:8000/api';

function TagEditor({ label, icon, tags, setTags, color, defaultOpen = false }) {
    const [input, setInput] = useState('');
    const [open, setOpen] = useState(defaultOpen);

    const addTag = () => {
        const tag = input.trim();
        if (tag && !tags.includes(tag)) {
            setTags([...tags, tag]);
            setInput('');
        }
    };

    const removeTag = (idx) => {
        setTags(tags.filter((_, i) => i !== idx));
    };

    const handleKeyDown = (e) => {
        if (e.key === 'Enter') { e.preventDefault(); addTag(); }
    };

    return (
        <div className="tag-section">
            <button className="tag-section-header" onClick={() => setOpen(!open)}>
                <div className="tag-section-left">
                    {icon}
                    <h3>{label}</h3>
                    <span className="tag-badge">{tags.length}</span>
                </div>
                <div className="tag-section-right">
                    {tags.length > 0 && (
                        <span className="clear-section" onClick={(e) => { e.stopPropagation(); setTags([]); }}>
                            <Trash2 size={12} /> Clear
                        </span>
                    )}
                    <ChevronDown size={16} className={`section-chevron ${open ? 'flipped' : ''}`} />
                </div>
            </button>

            <div className={`tag-section-body ${open ? 'open' : ''}`}>
                <div className="tag-input-row">
                    <input
                        type="text" value={input}
                        onChange={e => setInput(e.target.value)}
                        onKeyDown={handleKeyDown}
                        placeholder="Type a keyword and press Enter..."
                        className="tag-input"
                    />
                    <button className="tag-add-btn" onClick={addTag} disabled={!input.trim()}>
                        <Plus size={15} />
                        <span>Add</span>
                    </button>
                </div>
                <div className="tag-cloud">
                    {tags.length === 0 ? (
                        <p className="tag-empty">No keywords added yet</p>
                    ) : (
                        tags.map((tag, i) => (
                            <span key={i} className={`keyword-chip ${color}`}>
                                {tag}
                                <button className="chip-remove" onClick={() => removeTag(i)}><X size={11} /></button>
                            </span>
                        ))
                    )}
                </div>
            </div>
        </div>
    );
}

export default function Settings({ setPipeline }) {
    const [scanLimit, setScanLimit] = useState(2000);
    const [sTier, setSTier] = useState([]);
    const [aTier, setATier] = useState([]);
    const [jobKw, setJobKw] = useState([]);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [dirty, setDirty] = useState(false);
    const [initial, setInitial] = useState(null);
    const toast = useToast();

    useEffect(() => {
        axios.get(`${API}/settings`).then(res => {
            const d = res.data;
            setScanLimit(d.scan_limit);
            setSTier(d.s_tier_keywords || []);
            setATier(d.a_tier_keywords || []);
            setJobKw(d.job_keywords || []);
            setInitial(JSON.stringify(d));
            setLoading(false);
        }).catch(() => setLoading(false));
    }, []);

    // Track dirty state
    useEffect(() => {
        if (!initial) return;
        const current = JSON.stringify({
            scan_limit: parseInt(scanLimit),
            s_tier_keywords: sTier,
            a_tier_keywords: aTier,
            job_keywords: jobKw,
        });
        setDirty(current !== initial);
    }, [scanLimit, sTier, aTier, jobKw, initial]);

    const handleSave = async () => {
        setSaving(true);
        try {
            await axios.put(`${API}/settings`, {
                scan_limit: parseInt(scanLimit),
                s_tier_keywords: sTier,
                a_tier_keywords: aTier,
                job_keywords: jobKw,
            });
            setInitial(JSON.stringify({
                scan_limit: parseInt(scanLimit),
                s_tier_keywords: sTier,
                a_tier_keywords: aTier,
                job_keywords: jobKw,
            }));
            if (setPipeline) {
                setPipeline({ stage: 'scoring', progress: 'Settings applying...' });
            }
            toast('Settings saved! UI will update automatically.', 'success');
        } catch { toast('Failed to save settings', 'error'); }
        setSaving(false);
    };

    const handleExport = () => {
        const data = { scan_limit: parseInt(scanLimit), s_tier_keywords: sTier, a_tier_keywords: aTier, job_keywords: jobKw };
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'telescout-settings.json';
        a.click();
        URL.revokeObjectURL(url);
        toast('Settings exported', 'info');
    };

    const handleImport = () => {
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = '.json';
        input.onchange = (e) => {
            const file = e.target.files[0];
            if (!file) return;
            const reader = new FileReader();
            reader.onload = (ev) => {
                try {
                    const data = JSON.parse(ev.target.result);
                    if (data.s_tier_keywords) setSTier(data.s_tier_keywords);
                    if (data.a_tier_keywords) setATier(data.a_tier_keywords);
                    if (data.job_keywords) setJobKw(data.job_keywords);
                    if (data.scan_limit) setScanLimit(data.scan_limit);
                    toast('Settings imported — click Save to apply', 'success');
                } catch { toast('Invalid JSON file', 'error'); }
            };
            reader.readAsText(file);
        };
        input.click();
    };

    const handleReset = () => {
        if (!window.confirm('Reset all settings to empty? This will clear all keywords and reset the scan limit.')) return;
        setSTier([]);
        setATier([]);
        setJobKw([]);
        setScanLimit(2000);
        toast('Settings cleared — click Save to apply', 'warning');
    };

    if (loading) {
        return (
            <div className="settings-layout">
                <div className="settings-loading"><div className="spinner" /></div>
            </div>
        );
    }

    return (
        <div className="settings-layout animate-slide-up">
            <div className="glass-panel settings-panel">
                {/* Header */}
                <div className="settings-top">
                    <div className="settings-title-row">
                        <SettingsIcon size={20} />
                        <h2>Pipeline Settings</h2>
                    </div>
                    <div className="settings-actions-top">
                        <button className="settings-tool-btn" onClick={handleImport} title="Import settings">
                            <Upload size={14} /> Import
                        </button>
                        <button className="settings-tool-btn" onClick={handleExport} title="Export settings">
                            <Download size={14} /> Export
                        </button>
                        <button className="settings-tool-btn danger-tool" onClick={handleReset} title="Reset all settings">
                            <RotateCcw size={14} /> Reset All
                        </button>
                    </div>
                </div>

                {/* Scan limit */}
                <div className="scan-limit-row">
                    <div className="scan-limit-info">
                        <label>Messages per Group</label>
                        <p className="help-text">How many past messages to scan per group.</p>
                    </div>
                    <div className="scan-stepper">
                        <button
                            className="stepper-btn"
                            onClick={() => setScanLimit(prev => Math.max(10, Number(prev) - 10))}
                            title="Decrease"
                        >
                            <Minus size={14} />
                        </button>
                        <input
                            type="number"
                            value={scanLimit}
                            onChange={e => setScanLimit(e.target.value)}
                            onBlur={e => setScanLimit(Math.max(10, Math.min(10000, Number(e.target.value) || 10)))}
                            className="scan-input"
                            min="10"
                            max="10000"
                        />
                        <button
                            className="stepper-btn"
                            onClick={() => setScanLimit(prev => Math.min(10000, Number(prev) + 10))}
                            title="Increase"
                        >
                            <Plus size={14} />
                        </button>
                    </div>
                </div>

                <div className="settings-divider" />

                {/* Keyword editors */}
                <TagEditor
                    label="S-Tier Keywords"
                    icon={<Zap size={15} className="icon-tier1" />}
                    tags={sTier} setTags={setSTier} color="chip-s"
                    defaultOpen={true}
                />

                <TagEditor
                    label="A-Tier Keywords"
                    icon={<Briefcase size={15} className="icon-tier2" />}
                    tags={aTier} setTags={setATier} color="chip-a"
                />

                <TagEditor
                    label="Job Detection Keywords"
                    icon={<Search size={15} className="icon-accent" />}
                    tags={jobKw} setTags={setJobKw} color="chip-job"
                />

                {/* Save bar */}
                <div className={`save-bar ${dirty ? 'visible' : ''}`}>
                    <span className="unsaved-text">You have unsaved changes</span>
                    <button className="btn-save" onClick={handleSave} disabled={saving}>
                        {saving ? <Loader2 size={16} className="spinning" /> : <Save size={16} />}
                        {saving ? 'Saving...' : 'Save Settings'}
                    </button>
                </div>
            </div>
        </div>
    );
}
