import React, { useState, useMemo } from 'react';

// Mock data representing scraped jobs (filtered for PM and Growth roles only)
const mockJobs = [
  // NASDAQ 100 Companies
  { id: 1, title: "Senior Product Manager", company: "Apple", location: "Cupertino, CA", type: "Full-time", posted: "2025-01-30", source: "nasdaq100", department: "Product", salary: "$180k - $250k", url: "#", logo: "🍎" },
  { id: 2, title: "Product Manager II", company: "Microsoft", location: "Redmond, WA", type: "Full-time", posted: "2025-01-29", source: "nasdaq100", department: "Product", salary: "$160k - $220k", url: "#", logo: "🪟" },
  { id: 3, title: "Growth Manager", company: "Amazon", location: "Seattle, WA", type: "Full-time", posted: "2025-01-30", source: "nasdaq100", department: "Growth", salary: "$150k - $200k", url: "#", logo: "📦" },
  { id: 4, title: "Senior Product Manager", company: "NVIDIA", location: "Santa Clara, CA", type: "Full-time", posted: "2025-01-28", source: "nasdaq100", department: "Product", salary: "$200k - $280k", url: "#", logo: "🎮" },
  { id: 5, title: "Product Manager I", company: "Meta", location: "Menlo Park, CA", type: "Full-time", posted: "2025-01-30", source: "nasdaq100", department: "Product", salary: "$165k - $220k", url: "#", logo: "♾️" },
  { id: 6, title: "Senior Product Manager", company: "Google", location: "Mountain View, CA", type: "Full-time", posted: "2025-01-29", source: "nasdaq100", department: "Product", salary: "$190k - $270k", url: "#", logo: "🔍" },
  { id: 7, title: "Growth Manager", company: "Apple", location: "Austin, TX", type: "Full-time", posted: "2025-01-27", source: "nasdaq100", department: "Growth", salary: "$140k - $190k", url: "#", logo: "🍎" },
  { id: 8, title: "Product Manager II", company: "Amazon", location: "New York, NY", type: "Full-time", posted: "2025-01-30", source: "nasdaq100", department: "Product", salary: "$170k - $230k", url: "#", logo: "📦" },
  
  // Series A-E Startups (recently funded)
  { id: 9, title: "Senior Product Manager", company: "Nexus AI", location: "San Francisco, CA", type: "Full-time", posted: "2025-01-30", source: "series_c", department: "Product", salary: "$160k - $210k + equity", url: "#", logo: "🚀", funding: "Series C - $85M" },
  { id: 10, title: "Product Manager I", company: "Quantum Labs", location: "Boston, MA", type: "Full-time", posted: "2025-01-29", source: "series_b", department: "Product", salary: "$140k - $180k + equity", url: "#", logo: "⚛️", funding: "Series B - $45M" },
  { id: 11, title: "Growth Manager", company: "GreenTech Systems", location: "Denver, CO", type: "Full-time", posted: "2025-01-30", source: "series_a", department: "Growth", salary: "$120k - $160k + equity", url: "#", logo: "🌱", funding: "Series A - $18M" },
  { id: 12, title: "Senior Product Manager", company: "DataForge", location: "Remote", type: "Full-time", posted: "2025-01-28", source: "series_d", department: "Product", salary: "$180k - $240k + equity", url: "#", logo: "⚡", funding: "Series D - $150M" },
  { id: 13, title: "Product Manager II", company: "CyberShield", location: "Austin, TX", type: "Full-time", posted: "2025-01-30", source: "series_b", department: "Product", salary: "$150k - $190k + equity", url: "#", logo: "🛡️", funding: "Series B - $52M" },
  { id: 14, title: "Growth Manager", company: "Nexus AI", location: "San Francisco, CA", type: "Full-time", posted: "2025-01-29", source: "series_c", department: "Growth", salary: "$140k - $180k + equity", url: "#", logo: "🚀", funding: "Series C - $85M" },
  { id: 15, title: "Product Manager I", company: "FinStack", location: "New York, NY", type: "Full-time", posted: "2025-01-30", source: "series_a", department: "Product", salary: "$130k - $170k + equity", url: "#", logo: "💳", funding: "Series A - $22M" },
  { id: 16, title: "Senior Product Manager", company: "CloudNine", location: "Seattle, WA", type: "Full-time", posted: "2025-01-27", source: "series_e", department: "Product", salary: "$175k - $230k + equity", url: "#", logo: "☁️", funding: "Series E - $200M" },
  { id: 17, title: "Growth Manager", company: "HealthPulse", location: "Chicago, IL", type: "Full-time", posted: "2025-01-30", source: "series_b", department: "Growth", salary: "$130k - $170k + equity", url: "#", logo: "💊", funding: "Series B - $38M" },
  { id: 18, title: "Product Manager II", company: "Quantum Labs", location: "Remote", type: "Full-time", posted: "2025-01-29", source: "series_b", department: "Product", salary: "$145k - $185k + equity", url: "#", logo: "⚛️", funding: "Series B - $45M" },
];

const sourceLabels = {
  nasdaq100: { label: "NASDAQ 100", color: "#3B82F6", bg: "#1E3A5F" },
  series_a: { label: "Series A", color: "#10B981", bg: "#134E4A" },
  series_b: { label: "Series B", color: "#8B5CF6", bg: "#4C1D95" },
  series_c: { label: "Series C", color: "#F59E0B", bg: "#78350F" },
  series_d: { label: "Series D", color: "#EF4444", bg: "#7F1D1D" },
  series_e: { label: "Series E", color: "#EC4899", bg: "#831843" },
};

export default function JobTracker() {
  const [activeTab, setActiveTab] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedDepartment, setSelectedDepartment] = useState('all');
  const [savedJobs, setSavedJobs] = useState(new Set());
  const [sortBy, setSortBy] = useState('newest');

  const departments = useMemo(() => {
    const depts = new Set(mockJobs.map(job => job.department));
    return ['all', ...Array.from(depts).sort()];
  }, []);

  const filteredJobs = useMemo(() => {
    let jobs = [...mockJobs];
    
    // Filter by source tab
    if (activeTab !== 'all') {
      if (activeTab === 'nasdaq100') {
        jobs = jobs.filter(job => job.source === 'nasdaq100');
      } else if (activeTab === 'startups') {
        jobs = jobs.filter(job => job.source.startsWith('series_'));
      } else if (activeTab === 'saved') {
        jobs = jobs.filter(job => savedJobs.has(job.id));
      }
    }
    
    // Filter by search
    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      jobs = jobs.filter(job => 
        job.title.toLowerCase().includes(query) ||
        job.company.toLowerCase().includes(query) ||
        job.location.toLowerCase().includes(query)
      );
    }
    
    // Filter by department
    if (selectedDepartment !== 'all') {
      jobs = jobs.filter(job => job.department === selectedDepartment);
    }
    
    // Sort
    if (sortBy === 'newest') {
      jobs.sort((a, b) => new Date(b.posted) - new Date(a.posted));
    } else if (sortBy === 'company') {
      jobs.sort((a, b) => a.company.localeCompare(b.company));
    }
    
    return jobs;
  }, [activeTab, searchQuery, selectedDepartment, savedJobs, sortBy]);

  const toggleSaveJob = (jobId) => {
    setSavedJobs(prev => {
      const next = new Set(prev);
      if (next.has(jobId)) {
        next.delete(jobId);
      } else {
        next.add(jobId);
      }
      return next;
    });
  };

  const stats = useMemo(() => ({
    total: mockJobs.length,
    nasdaq: mockJobs.filter(j => j.source === 'nasdaq100').length,
    startups: mockJobs.filter(j => j.source.startsWith('series_')).length,
    saved: savedJobs.size,
    newToday: mockJobs.filter(j => j.posted === '2025-01-30').length,
  }), [savedJobs]);

  const formatDate = (dateStr) => {
    const date = new Date(dateStr);
    const today = new Date('2025-01-31');
    const diffDays = Math.floor((today - date) / (1000 * 60 * 60 * 24));
    if (diffDays === 0) return 'Today';
    if (diffDays === 1) return 'Yesterday';
    return `${diffDays}d ago`;
  };

  return (
    <div style={{
      minHeight: '100vh',
      background: 'linear-gradient(135deg, #0F0F1A 0%, #1A1A2E 50%, #16213E 100%)',
      fontFamily: "'Space Grotesk', 'Segoe UI', system-ui, sans-serif",
      color: '#E2E8F0',
      padding: '0',
    }}>
      {/* Header */}
      <header style={{
        background: 'rgba(15, 15, 26, 0.8)',
        backdropFilter: 'blur(20px)',
        borderBottom: '1px solid rgba(255,255,255,0.05)',
        padding: '24px 48px',
        position: 'sticky',
        top: 0,
        zIndex: 100,
      }}>
        <div style={{ maxWidth: '1400px', margin: '0 auto' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
              <div style={{
                width: '48px',
                height: '48px',
                background: 'linear-gradient(135deg, #6366F1 0%, #8B5CF6 100%)',
                borderRadius: '12px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '24px',
                boxShadow: '0 8px 32px rgba(99, 102, 241, 0.3)',
              }}>
                📋
              </div>
              <div>
                <h1 style={{ 
                  margin: 0, 
                  fontSize: '28px', 
                  fontWeight: 700,
                  background: 'linear-gradient(135deg, #E2E8F0 0%, #94A3B8 100%)',
                  WebkitBackgroundClip: 'text',
                  WebkitTextFillColor: 'transparent',
                }}>
                  Job Tracker
                </h1>
                <p style={{ margin: 0, fontSize: '14px', color: '#64748B' }}>
                  PM & Growth Roles | NASDAQ 100 + Funded Startups
                </p>
              </div>
            </div>
            
            <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
              <div style={{
                background: 'rgba(16, 185, 129, 0.1)',
                border: '1px solid rgba(16, 185, 129, 0.3)',
                borderRadius: '12px',
                padding: '12px 20px',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
              }}>
                <span style={{ 
                  width: '8px', 
                  height: '8px', 
                  background: '#10B981', 
                  borderRadius: '50%',
                  animation: 'pulse 2s infinite',
                }} />
                <span style={{ fontSize: '14px', color: '#10B981' }}>
                  {stats.newToday} new today
                </span>
              </div>
              <button style={{
                background: 'linear-gradient(135deg, #6366F1 0%, #8B5CF6 100%)',
                border: 'none',
                borderRadius: '12px',
                padding: '12px 24px',
                color: 'white',
                fontWeight: 600,
                fontSize: '14px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                boxShadow: '0 4px 16px rgba(99, 102, 241, 0.3)',
                transition: 'transform 0.2s, box-shadow 0.2s',
              }}
              onMouseOver={(e) => {
                e.currentTarget.style.transform = 'translateY(-2px)';
                e.currentTarget.style.boxShadow = '0 8px 24px rgba(99, 102, 241, 0.4)';
              }}
              onMouseOut={(e) => {
                e.currentTarget.style.transform = 'translateY(0)';
                e.currentTarget.style.boxShadow = '0 4px 16px rgba(99, 102, 241, 0.3)';
              }}
              >
                🔄 Run Scraper
              </button>
            </div>
          </div>

          {/* Stats Row */}
          <div style={{ display: 'flex', gap: '16px', marginBottom: '24px' }}>
            {[
              { label: 'Total Jobs', value: stats.total, icon: '📊', color: '#6366F1' },
              { label: 'NASDAQ 100', value: stats.nasdaq, icon: '🏢', color: '#3B82F6' },
              { label: 'Startups', value: stats.startups, icon: '🚀', color: '#10B981' },
              { label: 'Saved', value: stats.saved, icon: '⭐', color: '#F59E0B' },
            ].map((stat) => (
              <div key={stat.label} style={{
                background: 'rgba(255,255,255,0.03)',
                border: '1px solid rgba(255,255,255,0.06)',
                borderRadius: '12px',
                padding: '16px 24px',
                flex: 1,
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
              }}>
                <span style={{ fontSize: '24px' }}>{stat.icon}</span>
                <div>
                  <div style={{ fontSize: '24px', fontWeight: 700, color: stat.color }}>{stat.value}</div>
                  <div style={{ fontSize: '12px', color: '#64748B', textTransform: 'uppercase', letterSpacing: '0.5px' }}>{stat.label}</div>
                </div>
              </div>
            ))}
          </div>

          {/* Search & Filters */}
          <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
            <div style={{ 
              flex: 1, 
              position: 'relative',
            }}>
              <span style={{ 
                position: 'absolute', 
                left: '16px', 
                top: '50%', 
                transform: 'translateY(-50%)',
                fontSize: '18px',
                opacity: 0.5,
              }}>🔍</span>
              <input
                type="text"
                placeholder="Search jobs, companies, locations..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                style={{
                  width: '100%',
                  background: 'rgba(255,255,255,0.03)',
                  border: '1px solid rgba(255,255,255,0.1)',
                  borderRadius: '12px',
                  padding: '14px 16px 14px 48px',
                  fontSize: '15px',
                  color: '#E2E8F0',
                  outline: 'none',
                  transition: 'border-color 0.2s, box-shadow 0.2s',
                }}
                onFocus={(e) => {
                  e.target.style.borderColor = 'rgba(99, 102, 241, 0.5)';
                  e.target.style.boxShadow = '0 0 0 3px rgba(99, 102, 241, 0.1)';
                }}
                onBlur={(e) => {
                  e.target.style.borderColor = 'rgba(255,255,255,0.1)';
                  e.target.style.boxShadow = 'none';
                }}
              />
            </div>
            
            <select
              value={selectedDepartment}
              onChange={(e) => setSelectedDepartment(e.target.value)}
              style={{
                background: 'rgba(255,255,255,0.03)',
                border: '1px solid rgba(255,255,255,0.1)',
                borderRadius: '12px',
                padding: '14px 40px 14px 16px',
                fontSize: '15px',
                color: '#E2E8F0',
                outline: 'none',
                cursor: 'pointer',
                appearance: 'none',
                backgroundImage: `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath fill='%2394A3B8' d='M6 8L2 4h8z'/%3E%3C/svg%3E")`,
                backgroundRepeat: 'no-repeat',
                backgroundPosition: 'right 16px center',
              }}
            >
              {departments.map(dept => (
                <option key={dept} value={dept} style={{ background: '#1A1A2E' }}>
                  {dept === 'all' ? 'All Departments' : dept}
                </option>
              ))}
            </select>

            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              style={{
                background: 'rgba(255,255,255,0.03)',
                border: '1px solid rgba(255,255,255,0.1)',
                borderRadius: '12px',
                padding: '14px 40px 14px 16px',
                fontSize: '15px',
                color: '#E2E8F0',
                outline: 'none',
                cursor: 'pointer',
                appearance: 'none',
                backgroundImage: `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath fill='%2394A3B8' d='M6 8L2 4h8z'/%3E%3C/svg%3E")`,
                backgroundRepeat: 'no-repeat',
                backgroundPosition: 'right 16px center',
              }}
            >
              <option value="newest" style={{ background: '#1A1A2E' }}>Newest First</option>
              <option value="company" style={{ background: '#1A1A2E' }}>By Company</option>
            </select>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main style={{ maxWidth: '1400px', margin: '0 auto', padding: '32px 48px' }}>
        {/* Tabs */}
        <div style={{ 
          display: 'flex', 
          gap: '8px', 
          marginBottom: '32px',
          background: 'rgba(255,255,255,0.02)',
          padding: '6px',
          borderRadius: '16px',
          width: 'fit-content',
        }}>
          {[
            { id: 'all', label: 'All Jobs', count: stats.total },
            { id: 'nasdaq100', label: 'NASDAQ 100', count: stats.nasdaq },
            { id: 'startups', label: 'Funded Startups', count: stats.startups },
            { id: 'saved', label: 'Saved', count: stats.saved },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                background: activeTab === tab.id 
                  ? 'linear-gradient(135deg, rgba(99, 102, 241, 0.2) 0%, rgba(139, 92, 246, 0.2) 100%)'
                  : 'transparent',
                border: activeTab === tab.id 
                  ? '1px solid rgba(99, 102, 241, 0.3)' 
                  : '1px solid transparent',
                borderRadius: '12px',
                padding: '12px 24px',
                color: activeTab === tab.id ? '#E2E8F0' : '#64748B',
                fontWeight: 600,
                fontSize: '14px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                transition: 'all 0.2s',
              }}
            >
              {tab.label}
              <span style={{
                background: activeTab === tab.id ? 'rgba(99, 102, 241, 0.3)' : 'rgba(255,255,255,0.1)',
                padding: '2px 8px',
                borderRadius: '6px',
                fontSize: '12px',
              }}>
                {tab.count}
              </span>
            </button>
          ))}
        </div>

        {/* Jobs Grid */}
        <div style={{ 
          display: 'grid', 
          gridTemplateColumns: 'repeat(auto-fill, minmax(400px, 1fr))',
          gap: '20px',
        }}>
          {filteredJobs.map((job) => (
            <div
              key={job.id}
              style={{
                background: 'rgba(255,255,255,0.02)',
                border: '1px solid rgba(255,255,255,0.06)',
                borderRadius: '16px',
                padding: '24px',
                transition: 'all 0.3s',
                cursor: 'pointer',
                position: 'relative',
                overflow: 'hidden',
              }}
              onMouseOver={(e) => {
                e.currentTarget.style.background = 'rgba(255,255,255,0.04)';
                e.currentTarget.style.borderColor = 'rgba(99, 102, 241, 0.3)';
                e.currentTarget.style.transform = 'translateY(-4px)';
                e.currentTarget.style.boxShadow = '0 20px 40px rgba(0,0,0,0.3)';
              }}
              onMouseOut={(e) => {
                e.currentTarget.style.background = 'rgba(255,255,255,0.02)';
                e.currentTarget.style.borderColor = 'rgba(255,255,255,0.06)';
                e.currentTarget.style.transform = 'translateY(0)';
                e.currentTarget.style.boxShadow = 'none';
              }}
            >
              {/* Source Badge */}
              <div style={{
                position: 'absolute',
                top: '16px',
                right: '16px',
                background: sourceLabels[job.source].bg,
                color: sourceLabels[job.source].color,
                padding: '4px 12px',
                borderRadius: '8px',
                fontSize: '11px',
                fontWeight: 600,
                textTransform: 'uppercase',
                letterSpacing: '0.5px',
              }}>
                {sourceLabels[job.source].label}
              </div>

              {/* Company Logo & Info */}
              <div style={{ display: 'flex', alignItems: 'flex-start', gap: '16px', marginBottom: '16px' }}>
                <div style={{
                  width: '52px',
                  height: '52px',
                  background: 'rgba(255,255,255,0.05)',
                  borderRadius: '12px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: '28px',
                }}>
                  {job.logo}
                </div>
                <div style={{ flex: 1 }}>
                  <h3 style={{ 
                    margin: '0 0 4px 0', 
                    fontSize: '18px', 
                    fontWeight: 600,
                    color: '#F1F5F9',
                    paddingRight: '80px',
                  }}>
                    {job.title}
                  </h3>
                  <p style={{ margin: 0, fontSize: '14px', color: '#94A3B8' }}>
                    {job.company}
                  </p>
                  {job.funding && (
                    <p style={{ 
                      margin: '4px 0 0 0', 
                      fontSize: '12px', 
                      color: sourceLabels[job.source].color,
                      fontWeight: 500,
                    }}>
                      {job.funding}
                    </p>
                  )}
                </div>
              </div>

              {/* Job Details */}
              <div style={{ 
                display: 'flex', 
                flexWrap: 'wrap', 
                gap: '8px', 
                marginBottom: '16px' 
              }}>
                <span style={{
                  background: 'rgba(255,255,255,0.05)',
                  padding: '6px 12px',
                  borderRadius: '8px',
                  fontSize: '13px',
                  color: '#94A3B8',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                }}>
                  📍 {job.location}
                </span>
                <span style={{
                  background: 'rgba(255,255,255,0.05)',
                  padding: '6px 12px',
                  borderRadius: '8px',
                  fontSize: '13px',
                  color: '#94A3B8',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                }}>
                  🏷️ {job.department}
                </span>
                <span style={{
                  background: 'rgba(255,255,255,0.05)',
                  padding: '6px 12px',
                  borderRadius: '8px',
                  fontSize: '13px',
                  color: '#94A3B8',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                }}>
                  💰 {job.salary}
                </span>
              </div>

              {/* Footer */}
              <div style={{ 
                display: 'flex', 
                justifyContent: 'space-between', 
                alignItems: 'center',
                paddingTop: '16px',
                borderTop: '1px solid rgba(255,255,255,0.06)',
              }}>
                <span style={{ 
                  fontSize: '13px', 
                  color: '#64748B',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                }}>
                  🕐 {formatDate(job.posted)}
                </span>
                <div style={{ display: 'flex', gap: '8px' }}>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      toggleSaveJob(job.id);
                    }}
                    style={{
                      background: savedJobs.has(job.id) 
                        ? 'rgba(245, 158, 11, 0.2)' 
                        : 'rgba(255,255,255,0.05)',
                      border: savedJobs.has(job.id)
                        ? '1px solid rgba(245, 158, 11, 0.3)'
                        : '1px solid rgba(255,255,255,0.1)',
                      borderRadius: '8px',
                      padding: '8px 12px',
                      cursor: 'pointer',
                      fontSize: '16px',
                      transition: 'all 0.2s',
                    }}
                    title={savedJobs.has(job.id) ? 'Remove from saved' : 'Save job'}
                  >
                    {savedJobs.has(job.id) ? '⭐' : '☆'}
                  </button>
                  <button
                    style={{
                      background: 'linear-gradient(135deg, #6366F1 0%, #8B5CF6 100%)',
                      border: 'none',
                      borderRadius: '8px',
                      padding: '8px 16px',
                      color: 'white',
                      fontWeight: 600,
                      fontSize: '13px',
                      cursor: 'pointer',
                      transition: 'all 0.2s',
                    }}
                    onMouseOver={(e) => {
                      e.currentTarget.style.opacity = '0.9';
                    }}
                    onMouseOut={(e) => {
                      e.currentTarget.style.opacity = '1';
                    }}
                  >
                    Apply →
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>

        {filteredJobs.length === 0 && (
          <div style={{
            textAlign: 'center',
            padding: '80px 20px',
            color: '#64748B',
          }}>
            <div style={{ fontSize: '48px', marginBottom: '16px' }}>🔍</div>
            <h3 style={{ margin: '0 0 8px 0', color: '#94A3B8' }}>No jobs found</h3>
            <p style={{ margin: 0 }}>Try adjusting your filters or search query</p>
          </div>
        )}
      </main>

      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.5; }
        }
        * {
          box-sizing: border-box;
        }
        ::placeholder {
          color: #475569;
        }
      `}</style>
    </div>
  );
}
