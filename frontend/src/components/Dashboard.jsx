import React, { useState, useEffect, useRef, useCallback } from 'react';
import axios from 'axios';
import {
    Briefcase, CheckCircle2, XCircle, Bookmark,
    Zap, Loader2, Calendar, X,
    Filter, Building2, MapPin, Tag, Search, MessageSquare,
    TrendingUp, ChevronDown, ExternalLink, Settings as SettingsIcon
} from 'lucide-react';
import { useToast } from '../App';
import Settings from './Settings';
import './Dashboard.css';

const API = 'http://localhost:8000/api';

/* Animated counter */
function AnimatedNum({ value }) {
    const [display, setDisplay] = useState(0);
    const prev = useRef(0);

    useEffect(() => {
        const start = prev.current;
        const end = value;
        if (start === end) return;
        const dur = 400;
        const t0 = performance.now();
        const tick = (now) => {
            const p = Math.min((now - t0) / dur, 1);
            const eased = 1 - Math.pow(1 - p, 3);
            setDisplay(Math.round(start + (end - start) * eased));
            if (p < 1) requestAnimationFrame(tick);
            else prev.current = end;
        };
        requestAnimationFrame(tick);
    }, [value]);

    return <>{display.toLocaleString()}</>;
}

export default function Dashboard({ pipeline, setPipeline }) {
    const [jobs, setJobs] = useState([]);
    const [stats, setStats] = useState({ total: 0, tier1: 0, tier2: 0, tier3: 0, raw_messages: 0 });
    const [filters, setFilters] = useState({ tier: 0, period: 'all', group: '', industry: '', city: '', skill: '' });
    const [filterOpts, setFilterOpts] = useState({ groups: [], industries: [], cities: [], skills: [] });
    const [selected, setSelected] = useState(null);
    const [search, setSearch] = useState('');
    const [filtersOpen, setFiltersOpen] = useState(false);
    const [settingsOpen, setSettingsOpen] = useState(false);
    const [phone, setPhone] = useState('');
    const toast = useToast();

    const filterParams = useCallback(() => {
        const p = {};
        if (filters.tier) p.tier = filters.tier;
        if (filters.period !== 'all') p.period = filters.period;
        if (filters.group) p.group = filters.group;
        if (filters.industry) p.industry = filters.industry;
        if (filters.city) p.city = filters.city;
        if (filters.skill) p.skill = filters.skill;
        return p;
    }, [filters]);

    const load = useCallback(async () => {
        try {
            const p = filterParams();
            const [j, s, f, su] = await Promise.all([
                axios.get(`${API}/jobs`, { params: { ...p, limit: 500 } }),
                axios.get(`${API}/stats`, { params: p }),
                axios.get(`${API}/filters`, { params: p }),
                axios.get(`${API}/setup`),
            ]);
            setJobs(j.data);
            setStats(s.data);
            setFilterOpts(f.data);
            if (su.data.phone_number) setPhone(su.data.phone_number);
        } catch { /* offline */ }
    }, [filterParams]);

    useEffect(() => {
        load();
        window.addEventListener('refreshData', load);
        return () => window.removeEventListener('refreshData', load);
    }, [load]);

    // Reload when pipeline completes
    useEffect(() => {
        if (pipeline?.stage === 'complete') load();
    }, [pipeline?.stage, load]);

    // Pipeline polling
    useEffect(() => {
        if (!pipeline || pipeline.stage === 'idle' || pipeline.stage === 'complete') return;
        const iv = setInterval(async () => {
            try {
                const res = await axios.get(`${API}/pipeline/status`);
                setPipeline(res.data);
            } catch { }
        }, 2000);
        return () => clearInterval(iv);
    }, [pipeline?.stage, setPipeline]);

    const setStatus = async (id, status) => {
        try {
            await axios.put(`${API}/jobs/${id}/status`, { status });
            setJobs(prev => prev.map(j => j.id === id ? { ...j, status } : j));
            if (selected?.id === id) setSelected(prev => ({ ...prev, status }));
            toast(`Marked as ${status}`, 'success');
        } catch { toast('Failed to update', 'error'); }
    };

    const activeFilterCount = [filters.group, filters.industry, filters.city, filters.skill].filter(Boolean).length;

    const filtered = jobs.filter(j =>
        !search || j.title?.toLowerCase().includes(search.toLowerCase()) ||
        j.summary?.toLowerCase().includes(search.toLowerCase()) ||
        j.original_text?.toLowerCase().includes(search.toLowerCase())
    );

    const fmtDate = (d) => d ? new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }) : '';
    const tierLabel = { 1: 'S-Tier', 2: 'A-Tier', 3: 'B-Tier' };

    return (
        <>
            <div className="dash animate-in">
                {/* ─── Header ─── */}
                <div className="dash-header">
                    {phone && <div className="phone-badge">📱 {phone}</div>}
                </div>

                {/* ─── Stats ─── */}
                <div className="stats-row">
                    <div role="button" className={`stat card clickable ${filters.tier === 0 ? '' : ''}`} onClick={() => { setFilters(f => ({ ...f, tier: 0 })); }}>
                        <div className="stat-icon scanned"><MessageSquare size={16} /></div>
                        <div className="stat-body">
                            <span className="stat-val"><AnimatedNum value={stats.raw_messages} /></span>
                            <span className="stat-lbl">Scanned</span>
                        </div>
                    </div>
                    <div role="button" className={`stat card clickable ${filters.tier === 0 ? '' : ''}`} onClick={() => { setFilters(f => ({ ...f, tier: 0 })); }}>
                        <div className="stat-icon jobs"><Briefcase size={16} /></div>
                        <div className="stat-body">
                            <span className="stat-val"><AnimatedNum value={stats.total} /></span>
                            <span className="stat-lbl">Total Jobs</span>
                        </div>
                    </div>
                    <div role="button" className={`stat card clickable ${filters.tier === 1 ? 'active-t1' : ''}`} onClick={() => setFilters(f => ({ ...f, tier: f.tier === 1 ? 0 : 1 }))}>
                        <div className="stat-icon t1"><Zap size={16} /></div>
                        <div className="stat-body">
                            <span className="stat-val t1"><AnimatedNum value={stats.tier1} /></span>
                            <span className="stat-lbl">S-Tier</span>
                        </div>
                    </div>
                    <div role="button" className={`stat card clickable ${filters.tier === 2 ? 'active-t2' : ''}`} onClick={() => setFilters(f => ({ ...f, tier: f.tier === 2 ? 0 : 2 }))}>
                        <div className="stat-icon t2"><TrendingUp size={16} /></div>
                        <div className="stat-body">
                            <span className="stat-val t2"><AnimatedNum value={stats.tier2} /></span>
                            <span className="stat-lbl">A-Tier</span>
                        </div>
                    </div>
                </div>

                {/* ─── Toolbar ─── */}
                <div className="toolbar card">
                    <div className="tool-left">
                        <div className="search-field">
                            <Search size={14} />
                            <input placeholder="Search jobs…" value={search} onChange={e => setSearch(e.target.value)} />
                            {search && <button className="clear-x" onClick={() => setSearch('')}><X size={13} /></button>}
                        </div>
                        <div className="period-group">
                            {[['all', 'All'], ['today', '24h'], ['week', '7d'], ['month', '30d']].map(([k, l]) => (
                                <button key={k} className={`period-btn ${filters.period === k ? 'on' : ''}`} onClick={() => setFilters(f => ({ ...f, period: k }))}>{l}</button>
                            ))}
                        </div>
                        <button className={`filter-btn ${filtersOpen ? 'on' : ''} ${activeFilterCount ? 'has' : ''}`} onClick={() => setFiltersOpen(p => !p)}>
                            <Filter size={14} />
                            {activeFilterCount > 0 && <span className="fbadge">{activeFilterCount}</span>}
                            <ChevronDown size={13} className={`fchev ${filtersOpen ? 'up' : ''}`} />
                        </button>
                    </div>
                    <div className="tool-right">
                        <span className="result-txt">{filtered.length} job{filtered.length !== 1 ? 's' : ''}</span>
                        <button className={`settings-btn ${settingsOpen ? 'on' : ''}`} onClick={() => setSettingsOpen(p => !p)}>
                            <SettingsIcon size={14} />
                            <span>Settings</span>
                            <ChevronDown size={13} className={`fchev ${settingsOpen ? 'up' : ''}`} />
                        </button>
                    </div>
                </div>

                {/* ─── Filter Drawer ─── */}
                <div className={`adv-filters ${filtersOpen ? 'open' : ''}`}>
                    <div className="adv-inner card">
                        <div className="filter-grid">
                            {[
                                { key: 'group', label: 'Group', icon: <MessageSquare size={12} />, opts: filterOpts.groups },
                                { key: 'industry', label: 'Industry', icon: <Building2 size={12} />, opts: filterOpts.industries },
                                { key: 'city', label: 'City', icon: <MapPin size={12} />, opts: filterOpts.cities },
                                { key: 'skill', label: 'Skill', icon: <Tag size={12} />, opts: filterOpts.skills },
                            ].map(f => (
                                <div key={f.key} className="fg">
                                    <label>{f.icon} {f.label}</label>
                                    <select value={filters[f.key]} onChange={e => setFilters(prev => ({ ...prev, [f.key]: e.target.value }))}>
                                        <option value="">All</option>
                                        {f.opts.map(o => <option key={o} value={o}>{o}</option>)}
                                    </select>
                                </div>
                            ))}
                        </div>
                        {activeFilterCount > 0 && (
                            <button className="clear-filters" onClick={() => setFilters(f => ({ ...f, group: '', industry: '', city: '', skill: '' }))}>
                                <X size={12} /> Clear filters
                            </button>
                        )}
                    </div>
                </div>

                {/* ─── Inline Settings ─── */}
                <div className={`inline-settings ${settingsOpen ? 'open' : ''}`}>
                    <div className="inline-settings-inner">
                        {settingsOpen && <Settings setPipeline={setPipeline} />}
                    </div>
                </div>

                {/* ─── Pipeline progress ─── */}
                {pipeline && !['idle', 'complete'].includes(pipeline.stage) && (
                    <div className="pipeline-bar card animate-in">
                        <div className="pipe-stages">
                            {[['collecting', 'Collecting'], ['scoring', 'Scoring']].map(([k, l], i) => (
                                <React.Fragment key={k}>
                                    {i > 0 && <div className="pipe-line" />}
                                    <div className={`pipe-stage ${pipeline.stage === k ? 'active' : ''} ${(['collecting'].indexOf(k) < ['collecting', 'scoring'].indexOf(pipeline.stage)) ? 'done' : ''
                                        }`}>
                                        <span className="pipe-dot" />
                                        <span>{l}</span>
                                    </div>
                                </React.Fragment>
                            ))}
                        </div>
                        {pipeline.progress && <p className="pipe-detail">{pipeline.progress}</p>}
                    </div>
                )}

                {/* ─── Job grid ─── */}
                <div className="job-area">
                    {filtered.length === 0 ? (
                        <div className="empty-state card">
                            <Briefcase size={36} strokeWidth={1.2} />
                            <h3>{jobs.length === 0 ? 'No jobs found' : 'No matching jobs'}</h3>
                            <p>{jobs.length === 0 ? 'Run the pipeline to scan your Telegram groups.' : 'Try adjusting your search or filters.'}</p>
                        </div>
                    ) : (
                        <div className="job-grid">
                            {filtered.map(j => (
                                <article key={j.id} className={`job card tier-line-${j.tier}`} onClick={() => setSelected(j)}>
                                    <div className="job-head">
                                        <span className={`tier-badge t${j.tier}`}>{tierLabel[j.tier]}</span>
                                        <span className="job-date">{fmtDate(j.message_date)}</span>
                                    </div>
                                    <h3 className="job-title">{j.title}</h3>
                                    <p className="job-summary">{j.summary}</p>
                                    {(j.industry || j.city || j.matched_skills) && (
                                        <div className="job-tags">
                                            {j.industry && <span className="jtag ind">{j.industry}</span>}
                                            {j.city && <span className="jtag loc">{j.city}</span>}
                                            {j.matched_skills?.split(',').filter(Boolean).slice(0, 2).map(s => (
                                                <span key={s} className="jtag skill">{s.trim()}</span>
                                            ))}
                                        </div>
                                    )}
                                    <div className="job-foot">
                                        <span className="job-src">{j.source_group}</span>
                                        <span className={`job-status s-${j.status?.toLowerCase()}`}>{j.status}</span>
                                    </div>
                                </article>
                            ))}
                        </div>
                    )}
                </div>
            </div>

            {/* ─── Modal ─── */}
            {selected && (
                <div className="modal-bg" onClick={() => setSelected(null)}>
                    <div className="modal card animate-in" onClick={e => e.stopPropagation()}>
                        <div className="modal-head">
                            <span className={`tier-badge t${selected.tier}`}>{tierLabel[selected.tier]}</span>
                            <button className="modal-x" onClick={() => setSelected(null)}><X size={18} /></button>
                        </div>
                        <h2 className="modal-title">{selected.title}</h2>
                        <div className="modal-meta">
                            {selected.industry && <span><Building2 size={13} /> {selected.industry}</span>}
                            {selected.city && <span><MapPin size={13} /> {selected.city}</span>}
                            <span><Calendar size={13} /> {fmtDate(selected.message_date)}</span>
                            <span><MessageSquare size={13} /> {selected.source_group}</span>
                        </div>
                        {selected.matched_skills && (
                            <div className="modal-skills">
                                {selected.matched_skills.split(',').filter(Boolean).map(s => (
                                    <span key={s} className="jtag skill">{s.trim()}</span>
                                ))}
                            </div>
                        )}
                        {selected.summary && <div className="modal-summary">{selected.summary}</div>}
                        <div className="modal-post">
                            <h4>Original Post</h4>
                            <pre className="post-content">{selected.original_text}</pre>
                        </div>
                    </div>
                </div>
            )}
        </>
    );
}
