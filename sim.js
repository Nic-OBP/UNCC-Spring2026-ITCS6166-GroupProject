// sim.js (Core Logic)

document.getElementById('runSim').addEventListener('click', updateSimulation);

function updateSimulation() {
    // 1. Get User Constraints
    const maxAllowedLatency = parseFloat(document.getElementById('constraintLatency').value);
    const maxAllowedLoss = parseFloat(document.getElementById('constraintLoss').value);
    
    // 2. Get Scenario Inputs (Load)
    const utilization = parseInt(document.getElementById('trafficSlider').value) / 100; // 0.0 to 1.5
    document.getElementById('loadDisplay').innerText = (utilization * 100).toFixed(0) + "%";

    // 3. Define the constant properties from your synopsis
    const properties = {
        cable: { propDelay: 20, bandwidth: 2 }, // 20ms base delay, 2Gbps
        fiber: { propDelay: 10, bandwidth: 10 } // 10ms base delay, 10Gbps
    };

    // --- 4. MODEL DESIGN A: LEGACY (Cable + CUBIC) ---
    // (CUBIC is loss-based, fills buffers, causing bloat)
    
    // Model Latency = base propagation + (bufferbloat factor * utilization)
    // Legacy TCP allows buffers to fill to nearly 100ms when congested.
    let latencyA = properties.cable.propDelay; 
    if (utilization > 0.8) {
        latencyA += (utilization - 0.8) * 200; // Bufferbloat starts, adds up to 140ms extra delay
    } else {
        latencyA += utilization * 10; // Simple queuing
    }

    // Model Loss = (Congestion factor * utilization).
    let lossA = 0;
    if (utilization > 1.0) {
        lossA = (utilization - 1.0) * 10; // Direct packet drops when bandwidth is exceeded
    } else {
        lossA = 0.1; // Baseline small loss
    }

    // --- 5. MODEL DESIGN B: MODERN (Fiber + QUIC/BBR) ---
    // (BBR is model-based, keeps latency low. QUIC avoids handshakes.)

    // Model Latency: BBR actively keeps buffers empty.
    let latencyB = properties.fiber.propDelay; 
    latencyB += utilization * 5; // Minimal queuing even at high load.

    // Model Loss: BBR reacts faster than CUBIC, but at extreme overload, drops happen.
    let lossB = 0;
    if (utilization > 1.1) {
        lossB = (utilization - 1.1) * 5; // BBR handles 110% load better than CUBIC
    } else {
        lossB = 0.01; // Extremely low base loss
    }


    // 6. UPDATE DISPLAY AND CHECK PASS/FAIL
    displayAndCheck('stackA', latencyA, lossA, maxAllowedLatency, maxAllowedLoss);
    displayAndCheck('stackB', latencyB, lossB, maxAllowedLatency, maxAllowedLoss);
}

// Helper to update the UI and apply color codes (Passed/Failed)
function displayAndCheck(stackId, lat, loss, maxLat, maxLoss) {
    // Update numerical results
    document.getElementById(stackId + 'Lat').innerText = lat.toFixed(1);
    document.getElementById(stackId + 'Loss').innerText = loss.toFixed(2);

    // Run the constraint logic (The Maximization Problem Solver)
    const statusDiv = document.getElementById(stackId + 'Status');
    
    // IF results pass BOTH constraints
    if (lat <= maxLat && loss <= maxLoss) {
        statusDiv.innerText = "PASSED";
        statusDiv.style.backgroundColor = "#2ecc71"; // Green
    } else {
        // Find which one failed
        let reason = "FAILED";
        if (lat > maxLat) reason += " (Latency)";
        if (loss > maxLoss) reason += " (Loss)";
        
        statusDiv.innerText = reason;
        statusDiv.style.backgroundColor = "#e74c3c"; // Red
    }
}

// Run initial simulation on load
updateSimulation();