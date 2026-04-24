/* EcoPredict v4.0 | Premium Inference Logic */

// Global Chart References
let ecoGaugeChart = null;
let comparisonChart = null;

// Design Tokens (Sync with CSS)
const THEME = {
    emerald: '#10B981',
    emeraldGlow: 'rgba(16, 185, 129, 0.4)',
    blue: '#3B82F6',
    slate400: '#94A3B8',
    slate900: '#0F172A',
    deepNavy: '#020617',
    glassBorder: 'rgba(255, 255, 255, 0.08)',
    red: '#EF4444',
    amber: '#F59E0B'
};

document.addEventListener('DOMContentLoaded', () => {
    // ── 1. Interactivity: Mouse Blob Movement ───────
    const blob1 = document.querySelector('.blob-1');
    const blob2 = document.querySelector('.blob-2');
    
    document.addEventListener('mousemove', (e) => {
        const x = e.clientX / window.innerWidth;
        const y = e.clientY / window.innerHeight;
        
        if(blob1) blob1.style.transform = `translate(${x * 50}px, ${y * 50}px)`;
        if(blob2) blob2.style.transform = `translate(${x * -30}px, ${y * -30}px)`;
    });

    // ── 0. Custom Dropdown Transformation ──────────
    setupCustomSelects();

    // ── Team Dropdown ──────────────────────────────
    const teamBtn   = document.getElementById('team-btn');
    const teamPanel = document.getElementById('team-panel');

    if (teamBtn && teamPanel) {
        teamBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            const isOpen = teamPanel.classList.toggle('team-panel-open');
            teamBtn.setAttribute('aria-expanded', isOpen);
            teamPanel.setAttribute('aria-hidden', !isOpen);
        });

        // Close when clicking outside
        document.addEventListener('click', (e) => {
            if (!teamBtn.contains(e.target) && !teamPanel.contains(e.target)) {
                teamPanel.classList.remove('team-panel-open');
                teamBtn.setAttribute('aria-expanded', 'false');
                teamPanel.setAttribute('aria-hidden', 'true');
            }
        });

        // Close on Escape
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && teamPanel.classList.contains('team-panel-open')) {
                teamPanel.classList.remove('team-panel-open');
                teamBtn.setAttribute('aria-expanded', 'false');
                teamBtn.focus();
            }
        });
    }

    // ── 1. Input Synchronization ─────────────────────
    const controls = [
        { id: 'distance_km',    label: 'dist-val',   suffix: ' km' },
        { id: 'engine_size',    label: 'engine-val', suffix: ' L' },
        { id: 'age_of_vehicle', label: 'age-val',    suffix: ' yrs' },
    ];

    controls.forEach(({ id, label, suffix }) => {
        const el = document.getElementById(id);
        const lb = document.getElementById(label);
        if (el && lb) {
            el.addEventListener('input', () => {
                lb.textContent = el.value + suffix;
            });
        }
    });

    // ── 2. Conditional UI (State Factor) ─────────────
    const fuelSelect = document.getElementById('fuel_type');
    const stateContainer = document.getElementById('state-container');
    
    if (fuelSelect && stateContainer) {
        // Initial check on load
        stateContainer.style.display = (fuelSelect.value === 'Electric') ? 'flex' : 'none';
        
        // Listen for changes from the custom dropdown logic
        fuelSelect.addEventListener('change', (e) => {
            stateContainer.style.display = (e.target.value === 'Electric') ? 'flex' : 'none';
        });
    }

    // ── 3. Initialize Visuals ────────────────────────
    initCharts();
    renderHistory();

    // ── 4. Form Execution Engine ────────────────────
    const form = document.getElementById('emissions-form');
    const submitBtn = document.getElementById('submit-btn');

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        // UI Feedback: Locked State
        submitBtn.disabled = true;
        const originalContent = submitBtn.innerHTML;
        submitBtn.innerHTML = '<span class="btn-content">Inference in Progress...</span>';

        const payload = {
            vehicle_type:       document.getElementById('vehicle_type').value,
            fuel_type:          document.getElementById('fuel_type').value,
            road_type:          document.getElementById('road_type').value,
            traffic_conditions: document.getElementById('traffic_conditions').value,
            state:              document.getElementById('state').value,
            distance_km:        parseFloat(document.getElementById('distance_km').value),
            engine_size:        parseFloat(document.getElementById('engine_size').value),
            speed:              50, 
            temperature:        25, 
            age_of_vehicle:     parseInt(document.getElementById('age_of_vehicle').value),
            mileage:            50000,
        };

        try {
            const res = await fetch('/predict', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            const data = await res.json();

            if (data.success) {
                updateUI(data, payload);
                saveHistory(payload, data.prediction);
                renderHistory();
                
                // Visual Anchor to results
                document.getElementById('insights').scrollIntoView({ behavior: 'smooth', block: 'center' });
            } else {
                handleError(data.error);
            }
        } catch (err) {
            handleError('Network latency exceeded. Check analytical server status.');
        } finally {
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalContent;
        }
    });

    // ── 5. Archive Management ────────────────────────
    const modal = document.getElementById('confirm-modal');
    const modalCancel = document.getElementById('modal-cancel');
    const modalConfirm = document.getElementById('modal-confirm');

    function openModal() {
        modal.classList.add('modal-open');
        modal.setAttribute('aria-hidden', 'false');
        modalConfirm.focus();
    }

    function closeModal() {
        modal.classList.remove('modal-open');
        modal.setAttribute('aria-hidden', 'true');
    }

    document.getElementById('clear-history').addEventListener('click', openModal);

    modalCancel.addEventListener('click', closeModal);

    modalConfirm.addEventListener('click', () => {
        localStorage.removeItem('co2_history');
        renderHistory();
        closeModal();
    });

    // Close on backdrop click
    modal.addEventListener('click', (e) => {
        if (e.target === modal) closeModal();
    });

    // Close on Escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && modal.classList.contains('modal-open')) closeModal();
    });
});

// ── UI Synchronization ───────────────────────────────
function updateUI(data, payload) {
    const valEl = document.getElementById('co2-result');
    const pred = data.prediction;
    
    // Smooth Transition for value
    valEl.textContent = pred.toFixed(3);

    // Breakdown Module
    const chipBox = document.getElementById('breakdown-details');
    const b = data.breakdown;
    chipBox.innerHTML = `
        <div class="chip">Fuel Volume: ${b.fuel_used_liters} L</div>
        <div class="chip">Grid Intensity: ${b.grid_emission_factor}</div>
        <div class="chip">State Vector: ${b.state_emission_factor}</div>
    `;

    // Dynamic Theming based on Grade
    let statusColor = THEME.emerald;
    let grade = 'A';
    
    if (pred > 15) { statusColor = THEME.amber; grade = 'B'; }
    if (pred > 30) { statusColor = THEME.red; grade = 'C'; }
    if (pred > 60) { statusColor = '#7F1D1D'; grade = 'F'; }

    // Update Analytics Component 1: Gauge
    const maxReference = 120; 
    const clamped = Math.min(pred, maxReference);
    ecoGaugeChart.data.datasets[0].data = [clamped, maxReference - clamped];
    ecoGaugeChart.data.datasets[0].backgroundColor = [statusColor, 'rgba(255,255,255,0.05)'];
    ecoGaugeChart.update();

    const gradeTag = document.getElementById('eco-score-text');
    gradeTag.textContent = grade;
    gradeTag.style.color = statusColor;

    // Update Analytics Component 2: Benchmarking
    comparisonChart.data.datasets[0].data[1] = pred;
    comparisonChart.data.datasets[0].backgroundColor[1] = statusColor;
    comparisonChart.update();
}

function initCharts() {
    // Shared Chart Config
    Chart.defaults.color = THEME.slate400;
    Chart.defaults.font.family = "'Inter', sans-serif";

    // 1. Predictive Performance Gauge
    const ctxG = document.getElementById('ecoGauge').getContext('2d');
    ecoGaugeChart = new Chart(ctxG, {
        type: 'doughnut',
        data: {
            datasets: [{
                data: [0, 100],
                backgroundColor: [THEME.emerald, 'rgba(255,255,255,0.05)'],
                borderWidth: 0,
                circumference: 180,
                rotation: 270,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '88%',
            plugins: { legend: { display: false }, tooltip: { enabled: false } }
        }
    });

    // 2. National Comparative Bar
    const ctxB = document.getElementById('comparisonChart').getContext('2d');
    comparisonChart = new Chart(ctxB, {
        type: 'bar',
        data: {
            labels: ['Indian Avg', 'Current'],
            datasets: [{
                label: 'kg CO2',
                data: [3.5, 0],
                backgroundColor: [THEME.blue, THEME.emerald],
                borderRadius: 4,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                y: { display: false, beginAtZero: true },
                x: { grid: { display: false }, ticks: { font: { size: 9 } } }
            }
        }
    });
}

// ── Persistence Engine ───────────────────────────────
function saveHistory(p, pred) {
    let hist = JSON.parse(localStorage.getItem('co2_history') || '[]');
    const entry = {
        meta: `${p.fuel_type} ${p.vehicle_type}`,
        detail: `${p.distance_km}km Journey`,
        pred: pred.toFixed(2),
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };
    hist.unshift(entry);
    if (hist.length > 12) hist.pop(); 
    localStorage.setItem('co2_history', JSON.stringify(hist));
}

function renderHistory() {
    const list = document.getElementById('history-container');
    const hist = JSON.parse(localStorage.getItem('co2_history') || '[]');
    
    if (hist.length === 0) {
        list.innerHTML = '<p class="arc-meta">Archive currently empty.</p>';
        return;
    }

    list.innerHTML = hist.map(h => `
        <div class="archive-item">
            <div>
                <span class="arc-spec">${h.meta}</span>
                <span class="arc-meta">${h.detail} • ${h.time}</span>
            </div>
            <span class="arc-result">${h.pred} kg</span>
        </div>
    `).join('');
}

function setupCustomSelects() {
    const x = document.getElementsByTagName("select");
    const l = x.length;
    
    for (let i = 0; i < l; i++) {
        const selElmnt = x[i];
        const ll = selElmnt.length;
        
        // Check if already transformed
        if (selElmnt.parentNode.classList.contains("custom-select")) continue;

        // Wrap the native select
        const divWrapper = document.createElement("DIV");
        divWrapper.setAttribute("class", "custom-select");
        selElmnt.parentNode.insertBefore(divWrapper, selElmnt);
        divWrapper.appendChild(selElmnt);
        selElmnt.classList.add("select-hide"); // Hide original
        
        // Create selected display
        const a = document.createElement("DIV");
        a.setAttribute("class", "select-selected");
        a.innerHTML = selElmnt.options[selElmnt.selectedIndex].innerHTML;
        divWrapper.appendChild(a);
        
        // Create options container
        const b = document.createElement("DIV");
        b.setAttribute("class", "select-items show-transition"); 
        
        for (let j = 0; j < ll; j++) {
            const c = document.createElement("DIV");
            c.innerHTML = selElmnt.options[j].innerHTML;
            if (j === selElmnt.selectedIndex) c.classList.add("same-as-selected");
            
            c.addEventListener("click", function(e) {
                const s = this.parentNode.parentNode.getElementsByTagName("select")[0];
                const sl = s.length;
                const h = this.parentNode.previousSibling;
                
                for (let k = 0; k < sl; k++) {
                    if (s.options[k].innerHTML == this.innerHTML) {
                        s.selectedIndex = k;
                        h.innerHTML = this.innerHTML;
                        const y = this.parentNode.getElementsByClassName("same-as-selected");
                        const yl = y.length;
                        for (let m = 0; m < yl; m++) {
                            y[m].removeAttribute("class");
                        }
                        this.setAttribute("class", "same-as-selected");
                        
                        // Trigger 'change' event on the original select
                        s.dispatchEvent(new Event('change'));
                        break;
                    }
                }
                h.click();
            });
            b.appendChild(c);
        }
        divWrapper.appendChild(b);
        
        a.addEventListener("click", function(e) {
            e.stopPropagation();
            closeAllSelect(this);
            this.nextSibling.classList.toggle("show");
            this.classList.toggle("select-arrow-active");
        });
    }

    function closeAllSelect(elmnt) {
        const x = document.getElementsByClassName("select-items");
        const y = document.getElementsByClassName("select-selected");
        const xl = x.length;
        const yl = y.length;
        const arrNo = [];
        for (let i = 0; i < yl; i++) {
            if (elmnt == y[i]) {
                arrNo.push(i);
            } else {
                y[i].classList.remove("select-arrow-active");
            }
        }
        for (let i = 0; i < xl; i++) {
            if (arrNo.indexOf(i)) {
                x[i].classList.remove("show");
            }
        }
    }

    document.addEventListener("click", () => closeAllSelect());
}

function handleError(msg) {
    console.error(`Inference System Error: ${msg}`);
}

