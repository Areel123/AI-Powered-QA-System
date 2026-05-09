const API_URL = 'http://localhost:8000';

async function loadAnalytics() {
    try {
        const response = await fetch(`${API_URL}/api/analytics`);
        const data = await response.json();

        if (data.error) throw new Error(data.error);

        // Update Summary Cards
        document.getElementById('totalQueries').innerText = data.summary.total_queries;
        document.getElementById('avgLatency').innerText = data.summary.avg_total_latency;
        document.getElementById('avgFaith').innerText = data.summary.avg_faithfulness;
        document.getElementById('avgRel').innerText = data.summary.avg_relevance;

        renderCharts(data.recent_data);
    } catch (error) {
        console.error('Failed to load analytics:', error);
    }
}

function renderCharts(recentData) {
    const labels = recentData.map((_, i) => `Q${i + 1}`);
    
    // Latency Chart
    new Chart(document.getElementById('latencyChart'), {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Search Latency',
                data: recentData.map(m => m.metrics.search_latency_sec * 1000),
                borderColor: '#6366f1',
                tension: 0.3
            }, {
                label: 'Embed Latency',
                data: recentData.map(m => m.metrics.embed_latency_sec * 1000),
                borderColor: '#10b981',
                tension: 0.3
            }]
        },
        options: {
            responsive: true,
            scales: { y: { beginAtZero: true, grid: { color: 'rgba(255,255,255,0.05)' } } }
        }
    });

    // Quality Chart
    new Chart(document.getElementById('qualityChart'), {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Faithfulness',
                data: recentData.map(m => m.evaluation?.faithfulness || 0),
                backgroundColor: 'rgba(99, 102, 241, 0.5)',
            }, {
                label: 'Relevance',
                data: recentData.map(m => m.evaluation?.relevance || 0),
                backgroundColor: 'rgba(16, 185, 129, 0.5)',
            }]
        },
        options: {
            responsive: true,
            scales: { y: { min: 0, max: 1, grid: { color: 'rgba(255,255,255,0.05)' } } }
        }
    });
}

loadAnalytics();
