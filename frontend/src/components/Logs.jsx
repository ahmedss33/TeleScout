import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { Terminal, RefreshCw, Search, ChevronDown, Copy, Trash2, ArrowDown, Filter } from 'lucide-react';
import { useToast } from '../App';
import './Logs.css';

const API = 'http://localhost:8000/api';

export default function Logs() {
    const [logs, setLogs] = useState([]);
    const [autoRefresh, setAutoRefresh] = useState(true);
    const [searchQuery, setSearchQuery] = useState('');
    const [levelFilter, setLevelFilter] = useState('all');
    const [showScrollBtn, setShowScrollBtn] = useState(false);
    const bottomRef = useRef(null);
    const outputRef = useRef(null);
    const toast = useToast();

    const fetchLogs = async () => {
        try {
            const res = await axios.get(`${API}/logs`);
            setLogs(res.data.logs || []);
        } catch (e) { console.error(e); }
    };

    useEffect(() => { fetchLogs(); }, []);

    useEffect(() => {
        if (!autoRefresh) return;
        const interval = setInterval(fetchLogs, 3000);
        return () => clearInterval(interval);
    }, [autoRefresh]);

    useEffect(() => {
        if (autoRefresh && bottomRef.current) {
            bottomRef.current.scrollIntoView({ behavior: 'smooth' });
        }
    }, [logs, autoRefresh]);

    const handleScroll = () => {
        if (!outputRef.current) return;
        const { scrollTop, scrollHeight, clientHeight } = outputRef.current;
        setShowScrollBtn(scrollHeight - scrollTop - clientHeight > 100);
    };

    const scrollToBottom = () => {
        if (bottomRef.current) bottomRef.current.scrollIntoView({ behavior: 'smooth' });
    };

    const copyLogs = () => {
        navigator.clipboard.writeText(logs.join('\n'));
        toast('Logs copied to clipboard', 'success');
    };

    const clearLogs = () => {
        setLogs([]);
        toast('Logs cleared locally', 'info');
    };

    // Categorize log lines
    const getLevel = (line) => {
        if (line.includes('✅') || line.includes('matched') || line.includes('found')) return 'match';
        if (line.includes('⚠️') || line.includes('❌') || line.includes('Error') || line.includes('error')) return 'error';
        if (line.includes('⏳') || line.includes('warning') || line.includes('Warning')) return 'warn';
        return 'info';
    };

    const filteredLogs = logs
        .map((line, i) => ({ text: line, index: i + 1, level: getLevel(line) }))
        .filter(l => {
            if (levelFilter !== 'all' && l.level !== levelFilter) return false;
            if (searchQuery && !l.text.toLowerCase().includes(searchQuery.toLowerCase())) return false;
            return true;
        });

    return (
        <div className="logs-layout animate-slide-up">
            <div className="glass-panel logs-panel">
                {/* Header */}
                <div className="logs-header">
                    <div className="logs-title-row">
                        <Terminal size={18} />
                        <h2>Live Bot Logs</h2>
                        <span className="log-count">{filteredLogs.length} lines</span>
                    </div>
                    <div className="logs-controls">
                        <label className="auto-toggle">
                            <input type="checkbox" checked={autoRefresh} onChange={() => setAutoRefresh(!autoRefresh)} />
                            <span className={`toggle-dot ${autoRefresh ? 'on' : ''}`} />
                            Auto
                        </label>
                        <button className="log-tool-btn" onClick={copyLogs} title="Copy all"><Copy size={14} /></button>
                        <button className="log-tool-btn" onClick={clearLogs} title="Clear"><Trash2 size={14} /></button>
                        <button className="log-tool-btn" onClick={fetchLogs} title="Refresh"><RefreshCw size={14} /></button>
                    </div>
                </div>

                {/* Toolbar */}
                <div className="logs-toolbar">
                    <div className="log-search">
                        <Search size={14} />
                        <input
                            type="text"
                            placeholder="Search logs..."
                            value={searchQuery}
                            onChange={e => setSearchQuery(e.target.value)}
                        />
                    </div>
                    <div className="level-pills">
                        {[['all', 'All'], ['match', 'Matches'], ['warn', 'Warnings'], ['error', 'Errors']].map(([k, l]) => (
                            <button
                                key={k}
                                className={`level-pill ${levelFilter === k ? 'active' : ''} ${k !== 'all' ? `level-${k}` : ''}`}
                                onClick={() => setLevelFilter(k)}
                            >
                                {l}
                            </button>
                        ))}
                    </div>
                </div>

                {/* Terminal output */}
                <div className="terminal-output" ref={outputRef} onScroll={handleScroll}>
                    {filteredLogs.length === 0 ? (
                        <p className="terminal-empty">
                            {logs.length === 0 ? 'No logs yet. Start the bot or trigger a scan.' : 'No logs match your filter.'}
                        </p>
                    ) : (
                        filteredLogs.map(l => (
                            <div key={l.index} className={`log-row level-${l.level}`}>
                                <span className="line-num">{l.index}</span>
                                <span className="line-text">{l.text}</span>
                            </div>
                        ))
                    )}
                    <div ref={bottomRef} />

                    {showScrollBtn && (
                        <button className="scroll-bottom-btn" onClick={scrollToBottom}>
                            <ArrowDown size={14} /> Bottom
                        </button>
                    )}
                </div>
            </div>
        </div>
    );
}
