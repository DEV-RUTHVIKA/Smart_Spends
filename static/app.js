async function postUpload(formEl) {
    const fileInput = document.getElementById('file-input');
    if (!fileInput.files.length) {
        alert('Please select a CSV file');
        return;
    }
    const formData = new FormData();
    formData.append('file', fileInput.files[0]);
    const res = await fetch('/upload', { method: 'POST', body: formData });
    const data = await res.json();
    if (res.ok) {
        document.getElementById('upload-alert').innerHTML = '<div class="alert alert-success">Upload successful</div>';
        renderResults(data.rows);
        await loadInsights();
    } else {
        document.getElementById('upload-alert').innerHTML = '<div class="alert alert-danger">Upload error: ' + (data.error || '') + '</div>';
    }
}

function renderResults(rows) {
    const container = document.getElementById('results');
    container.innerHTML = '';
    if (!rows || rows.length === 0) { container.innerText = 'No rows'; return; }
    const table = document.createElement('table');
    table.className = 'table table-sm';
    const thead = document.createElement('thead');
    thead.innerHTML = '<tr><th>#</th><th>Date</th><th>Merchant</th><th>Amount</th><th>Pred</th><th>Conf</th><th>Explain</th><th>Feedback</th></tr>';
    table.appendChild(thead);
    const tbody = document.createElement('tbody');
    rows.forEach((r, i) => {
        const tr = document.createElement('tr');
        tr.innerHTML = `<td>${i + 1}</td><td>${r.date || ''}</td><td>${r.merchant || ''}</td><td>${r.amount || ''}</td><td>${r.predicted_category || ''}</td><td>${(r.confidence || 0).toFixed(2)}</td><td>${r.explain_text || ''}</td><td><button class='btn btn-sm btn-outline-primary' onclick='giveFeedback(${r.id || ''})'>Correct</button></td>`;
        tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    container.appendChild(table);
    // store rows and draw chart
    currentRows = rows;
    drawChart(rows, currentChartType);
}

function drawChart(rows, type = 'pie') {
    const counts = {};
    rows.forEach(r => counts[r.predicted_category] = (counts[r.predicted_category] || 0) + Math.abs(Number(r.amount || 0)));
    const labels = Object.keys(counts);
    const data = labels.map(l => counts[l]);
    const ctx = document.getElementById('pieChart').getContext('2d');
    if (window._pieChart) window._pieChart.destroy();
    const colors = labels.map((_, i) => `hsl(${i * 40 % 360} 70% 60%)`);
    window._pieChart = new Chart(ctx, {
        type: type,
        data: {
            labels,
            datasets: [{
                label: 'Amount ($)',
                data,
                backgroundColor: colors,
                borderColor: colors,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    display: type === 'pie',
                    labels: {
                        font: { size: 15 }
                    }
                }
            },
            scales: type === 'bar' ? {
                y: {
                    beginAtZero: true,
                    title: { display: true, text: 'Amount ($)' }
                }
            } : {}
        }
    });
}

async function loadInsights() {
    try {
        console.log('Fetching insights...');
        // Add cache-busting timestamp to force fresh data
        const res = await fetch('/insights?t=' + Date.now(), {
            cache: 'no-store'
        });
        console.log('Insights response status:', res.status);
        const data = await res.json();
        console.log('Insights data:', data);
        const insightText = data.insight || 'No insights available';
        document.getElementById('insights-card').innerText = insightText;
        console.log('Insights updated successfully');
    } catch (err) {
        console.error('Error loading insights:', err);
        document.getElementById('insights-card').innerText = 'Error loading insights: ' + err.message;
    }
}

let currentChartType = 'pie';
let currentRows = [];

function switchChart(type) {
    currentChartType = type;
    document.getElementById('btn-pie').classList.toggle('active', type === 'pie');
    document.getElementById('btn-bar').classList.toggle('active', type === 'bar');
    if (currentRows.length > 0) {
        drawChart(currentRows, type);
    }
}

document.getElementById('upload-form').addEventListener('submit', function (e) { e.preventDefault(); postUpload(); });

// Admin
document.getElementById('edit-categories').addEventListener('click', async () => {
    const area = document.getElementById('admin-area');
    area.style.display = area.style.display === 'none' ? 'block' : 'none';
    if (area.style.display === 'block') {
        const res = await fetch('/admin/categories'); const data = await res.json();
        document.getElementById('categories-json').value = JSON.stringify(data, null, 2);
    }
});

document.getElementById('save-categories').addEventListener('click', async () => {
    const txt = document.getElementById('categories-json').value;
    try { JSON.parse(txt); } catch (e) { alert('Invalid JSON'); return; }
    const res = await fetch('/admin/categories', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: txt });
    if (res.ok) alert('Saved'); else alert('Error saving');
});

async function giveFeedback(id) {
    const corrected = prompt('Enter corrected category');
    if (!corrected) return;
    const res = await fetch('/feedback', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id, corrected_category: corrected }) });
    if (res.ok) alert('Saved'); else alert('Error');
}
