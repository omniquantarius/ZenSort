document.addEventListener('DOMContentLoaded', () => {
    // UI Elements
    const btnSetup = document.getElementById('btn-setup');
    const setupStatus = document.getElementById('setup-status');
    const targetDirInput = document.getElementById('target-dir');
    const btnScan = document.getElementById('btn-scan');
    const scanResults = document.getElementById('scan-results');
    const scanSummary = document.getElementById('scan-summary');
    const fileList = document.getElementById('file-list');
    const modelChoice = document.getElementById('model-choice');
    const btnPropose = document.getElementById('btn-propose');
    
    const phaseScan = document.getElementById('phase-scan');
    const phaseLoading = document.getElementById('phase-loading');
    const loadingText = document.getElementById('loading-text');
    const phaseReview = document.getElementById('phase-review');
    const proposalBody = document.getElementById('proposal-body');
    const btnCancel = document.getElementById('btn-cancel');
    const btnExecute = document.getElementById('btn-execute');
    const btnCancelGeneration = document.getElementById('btn-cancel-generation');
    
    const phaseSuccess = document.getElementById('phase-success');
    const btnRestart = document.getElementById('btn-restart');

    // State
    let scannedFiles = [];
    let currentPlan = [];
    let proposalAbortController = null;

    // --- Helper Functions ---
    const showPhase = (phaseElement) => {
        [phaseScan, phaseLoading, phaseReview, phaseSuccess].forEach(el => el.classList.add('hidden'));
        phaseElement.classList.remove('hidden');
    };

    const showLoading = (text) => {
        loadingText.textContent = text;
        showPhase(phaseLoading);
    };

    // --- Event Listeners ---

    // --- Helper: Load models from Ollama ---
    const loadModels = async () => {
        try {
            const modelRes = await fetch('/api/models');
            const modelData = await modelRes.json();
            if (modelData.models && modelData.models.length > 0) {
                modelChoice.innerHTML = '';
                modelData.models.forEach(m => {
                    const opt = document.createElement('option');
                    opt.value = m;
                    opt.textContent = m;
                    modelChoice.appendChild(opt);
                });
                // Add mock option at the end
                const mockOpt = document.createElement('option');
                mockOpt.value = 'mock';
                mockOpt.textContent = 'mock (Fast Testing)';
                modelChoice.appendChild(mockOpt);
            } else {
                modelChoice.innerHTML = '<option value="mock">mock (Fast Testing)</option>';
            }
        } catch (e) {
            console.error("Failed to load models list", e);
            modelChoice.innerHTML = '<option value="mock">mock (Fast Testing)</option>';
        }
    };

    // --- System Check (Ollama) ---
    const runSystemCheck = async (silent = false) => {
        if (!silent) {
            setupStatus.textContent = "Checking system...";
            setupStatus.className = "status-indicator loading";
        }
        btnSetup.disabled = true;

        try {
            const res = await fetch('/api/check_ollama', { method: 'GET' });
            const data = await res.json();
            
            if (data.installed && data.running) {
                setupStatus.textContent = "Ollama is installed and running!";
                setupStatus.className = "status-indicator success";
                // Refresh model list when Ollama is confirmed running
                await loadModels();
                
            } else if (data.installed && !data.running) {
                setupStatus.textContent = "Ollama is installed but service failed to start.";
                setupStatus.className = "status-indicator error";
            } else {
                setupStatus.textContent = "Ollama not found.";
                setupStatus.className = "status-indicator error";
                
                if (!silent) {
                    if (confirm("Ollama is not installed on your system. It is required to run the local AI.\n\nWould you like to automatically download and install it now?")) {
                        setupStatus.textContent = "Downloading & Installing Ollama...";
                        setupStatus.className = "status-indicator loading";
                        
                        const installRes = await fetch('/api/install_ollama', { method: 'POST' });
                        const installData = await installRes.json();
                        
                        if (installData.success) {
                            setupStatus.textContent = "Installation complete! Ollama is ready.";
                            setupStatus.className = "status-indicator success";
                            await loadModels();
                        } else {
                            setupStatus.textContent = "Installation failed. Please install manually.";
                            setupStatus.className = "status-indicator error";
                        }
                    } else {
                        setupStatus.textContent = "Installation cancelled.";
                    }
                }
            }
        } catch (err) {
            setupStatus.textContent = "Error communicating with backend.";
            setupStatus.className = "status-indicator error";
        } finally {
            btnSetup.disabled = false;
        }
    };

    btnSetup.addEventListener('click', () => runSystemCheck(false));
    
    // Automatically run the check silently when page loads
    runSystemCheck(true);
    
    // Browse Directory
    const btnBrowse = document.getElementById('btn-browse');
    if (btnBrowse) {
        btnBrowse.addEventListener('click', async () => {
            btnBrowse.disabled = true;
            try {
                const res = await fetch('/api/browse', { method: 'GET' });
                const data = await res.json();
                if (data.path) {
                    targetDirInput.value = data.path;
                }
            } catch (err) {
                console.error("Browse failed", err);
            } finally {
                btnBrowse.disabled = false;
            }
        });
    }

    // 2. Scan Directory
    btnScan.addEventListener('click', async () => {
        const target = targetDirInput.value.trim();
        if (!target) return alert("Please enter a directory path.");

        btnScan.disabled = true;
        btnScan.textContent = "Scanning...";

        try {
            const res = await fetch('/api/scan', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ target })
            });
            const data = await res.json();

            if (res.ok) {
                scannedFiles = data.files;
                scanSummary.textContent = `Found ${data.count} files (excluding folders).`;
                
                // Populate snippet list (max 5 items)
                fileList.innerHTML = '';
                const displayFiles = scannedFiles.slice(0, 5);
                displayFiles.forEach(f => {
                    const li = document.createElement('li');
                    li.textContent = f.filename;
                    fileList.appendChild(li);
                });
                if (scannedFiles.length > 5) {
                    const li = document.createElement('li');
                    li.textContent = `...and ${scannedFiles.length - 5} more files.`;
                    li.style.color = 'var(--text-muted)';
                    fileList.appendChild(li);
                }

                scanResults.classList.remove('hidden');
            } else {
                alert(data.error || "Failed to scan directory.");
                scanResults.classList.add('hidden');
            }
        } catch (err) {
            alert("Connection error.");
        } finally {
            btnScan.disabled = false;
            btnScan.textContent = "Scan";
        }
    });

    // 3. Generate Proposal
    btnPropose.addEventListener('click', async () => {
        showLoading("AI is analyzing your files...");

        const progressContainer = document.getElementById('progress-container');
        const progressText = document.getElementById('progress-text');
        const progressFill = document.getElementById('progress-fill');
        const loadingSub = document.getElementById('loading-sub');
        
        // Show progress bar specifically for proposal generation
        progressContainer.classList.remove('hidden');
        progressText.textContent = "Connecting to local AI...";
        progressFill.style.width = "0%";
        loadingSub.textContent = "This may take a few minutes depending on your model size and file count.";
        
        proposalAbortController = new AbortController();

        try {
            const res = await fetch('/api/propose', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                signal: proposalAbortController.signal,
                body: JSON.stringify({ 
                    files: scannedFiles,
                    model: modelChoice.value
                })
            });

            if (!res.ok) {
                const data = await res.json();
                alert(data.error || "AI generation failed.");
                showPhase(phaseScan);
                progressContainer.classList.add('hidden');
                return;
            }

            // Stream Reader pattern for NDJSON
            const reader = res.body.getReader();
            const decoder = new TextDecoder("utf-8");
            let buffer = "";

            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split("\n");
                
                for (let i = 0; i < lines.length - 1; i++) {
                    const line = lines[i].trim();
                    if (!line) continue;
                    
                    try {
                        const update = JSON.parse(line);
                        
                        if (update.status === 'processing') {
                            progressText.textContent = `Batch ${update.batch} of ${update.total} — ${update.message}`;
                            const percent = (update.batch / update.total) * 100;
                            progressFill.style.width = `${percent}%`;
                        } else if (update.status === 'error') {
                            alert(update.error || "AI Error encountered.");
                            showPhase(phaseScan);
                            progressContainer.classList.add('hidden');
                            return;
                        } else if (update.status === 'complete') {
                            currentPlan = update.plan;
                            const metrics = update.metrics || {};
                            
                            // --- Update Metrics Banner ---
                            const metricsBanner = document.getElementById('proposal-metrics');
                            const metricCategorized = document.getElementById('metric-categorized');
                            const metricUncategorized = document.getElementById('metric-uncategorized');
                            const metricFolders = document.getElementById('metric-folders');
                            
                            metricCategorized.textContent = metrics.categorized || 0;
                            metricUncategorized.textContent = metrics.uncategorized || 0;
                            metricFolders.textContent = metrics.unique_folders || 0;
                            
                            // Color the uncategorized metric red if there are any
                            if ((metrics.uncategorized || 0) > 0) {
                                metricUncategorized.style.color = '#ef4444';
                            } else {
                                metricUncategorized.style.color = '';
                            }
                            metricsBanner.classList.remove('hidden');
                            
                            // --- Quality Warning ---
                            const qualityWarning = document.getElementById('quality-warning');
                            const qualityDetail = document.getElementById('quality-warning-detail');
                            const uncatRatio = metrics.uncategorized_ratio || 0;
                            
                            if (uncatRatio > 0.3) {
                                const pct = Math.round(uncatRatio * 100);
                                qualityDetail.textContent = 
                                    `${pct}% of files (${metrics.uncategorized}/${metrics.total_files}) ` +
                                    `fell into "Uncategorized". Try a different model or review file names.`;
                                qualityWarning.classList.remove('hidden');
                            } else {
                                qualityWarning.classList.add('hidden');
                            }
                            
                            // Populate review table
                            proposalBody.innerHTML = '';
                            currentPlan.forEach(action => {
                                const tr = document.createElement('tr');
                                
                                const tdFile = document.createElement('td');
                                tdFile.textContent = action.filename;
                                
                                const tdArrow = document.createElement('td');
                                tdArrow.className = 'arrow';
                                tdArrow.textContent = '→';

                                const tdDest = document.createElement('td');
                                const span = document.createElement('span');
                                span.className = 'folder-badge';
                                
                                // Highlight uncategorized items differently
                                if (action.proposed_folder === 'Uncategorized') {
                                    span.classList.add('uncategorized');
                                    tr.classList.add('row-uncategorized');
                                }
                                
                                span.textContent = action.proposed_folder;
                                tdDest.appendChild(span);

                                tr.appendChild(tdFile);
                                tr.appendChild(tdArrow);
                                tr.appendChild(tdDest);
                                proposalBody.appendChild(tr);
                            });

                            progressContainer.classList.add('hidden');
                            showPhase(phaseReview);
                        }
                    } catch (e) {
                         console.error("JSON Error:", e, line);
                    }
                }
                buffer = lines[lines.length - 1];
            }
        } catch (err) {
            if (err.name === 'AbortError') {
                console.log("Generation aborted by user.");
            } else {
                alert("Connection error during AI proposal.");
            }
            showPhase(phaseScan);
            progressContainer.classList.add('hidden');
        } finally {
            proposalAbortController = null;
        }
    });

    // 3.5 Cancel Generation
    btnCancelGeneration.addEventListener('click', () => {
        if (proposalAbortController) {
            proposalAbortController.abort();
        }
    });

    // 4. Cancel Execution
    btnCancel.addEventListener('click', () => {
        showPhase(phaseScan);
    });

    // 5. Execute Plan
    btnExecute.addEventListener('click', async () => {
        showLoading("Moving files locally...");
        const progressContainer = document.getElementById('progress-container');
        const progressText = document.getElementById('progress-text');
        const progressFill = document.getElementById('progress-fill');
        const loadingSpinner = document.getElementById('loading-spinner');
        const loadingSub = document.getElementById('loading-sub');

        progressContainer.classList.remove('hidden');
        loadingSpinner.style.display = 'none'; // hide spinner during bar
        loadingSub.textContent = "Executing non-destructive sort...";

        try {
            const target = targetDirInput.value.trim();
            const res = await fetch('/api/execute', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ target, plan: currentPlan })
            });
            
            if (!res.ok) {
                const data = await res.json();
                alert(data.error || "Failed to organize files.");
                showPhase(phaseReview);
                return;
            }

            // Stream Reader pattern for NDJSON
            const reader = res.body.getReader();
            const decoder = new TextDecoder("utf-8");
            let buffer = "";

            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split("\n");
                
                // Process all complete lines
                for (let i = 0; i < lines.length - 1; i++) {
                    const line = lines[i].trim();
                    if (!line) continue;
                    
                    try {
                        const update = JSON.parse(line);
                        
                        if (update.status === 'success') {
                            progressText.textContent = `${update.progress} - Moved ${update.file}`;
                            // Parse progress (e.g. "5/10")
                            const parts = update.progress.split('/');
                            const percent = (parseInt(parts[0]) / parseInt(parts[1])) * 100;
                            progressFill.style.width = `${percent}%`;
                        } else if (update.status === 'error') {
                            console.error(`Error moving ${update.file}: ${update.error}`);
                        } else if (update.status === 'complete') {
                            showPhase(phaseSuccess);
                        }
                    } catch (e) {
                         console.error("JSON Error:", e, line);
                    }
                }
                // Keep the incomplete part
                buffer = lines[lines.length - 1];
            }
        } catch (err) {
            alert("Connection error during execution.");
            showPhase(phaseReview);
        } finally {
            // Reset loader state for next time
            progressContainer.classList.add('hidden');
            loadingSpinner.style.display = 'block';
            progressFill.style.width = '0%';
        }
    });

    // 6. Restart
    btnRestart.addEventListener('click', () => {
        scanResults.classList.add('hidden');
        scannedFiles = [];
        currentPlan = [];
        showPhase(phaseScan);
    });
    
    // 7. Undo
    const btnUndo = document.getElementById('btn-undo');
    if (btnUndo) {
        btnUndo.addEventListener('click', async () => {
            btnUndo.disabled = true;
            btnUndo.textContent = "Reverting...";
            
            try {
                const res = await fetch('/api/undo', { method: 'POST' });
                const data = await res.json();
                
                if (data.success) {
                    alert(data.message);
                    // Return to start
                    btnRestart.click();
                } else {
                    alert("Undo partially failed: " + data.error);
                }
            } catch (err) {
                alert("Connection error during Undo.");
            } finally {
                btnUndo.disabled = false;
                btnUndo.textContent = "Undo Last Sort";
            }
        });
    }

    // 8. Shutdown Server
    const btnShutdown = document.getElementById('btn-shutdown');
    if (btnShutdown) {
        btnShutdown.addEventListener('click', async () => {
            if (!confirm("Are you sure you want to shut down the ZenSort server?\n\nThis will completely stop the application.")) {
                return;
            }
            btnShutdown.disabled = true;
            btnShutdown.textContent = "Shutting down...";
            try {
                await fetch('/api/shutdown', { method: 'POST' });
            } catch (err) {
                // Expected — server dies before response completes
            }
            document.body.innerHTML = `
                <div style="display:flex;align-items:center;justify-content:center;height:100vh;background:#0f0f1a;">
                    <div style="text-align:center;color:#a0a0b8;font-family:Inter,sans-serif;">
                        <div style="font-size:3rem;margin-bottom:1rem;">👋</div>
                        <h1 style="color:white;margin-bottom:0.5rem;">Server Stopped</h1>
                        <p>ZenSort has been shut down. You can close this tab.</p>
                    </div>
                </div>
            `;
        });
    }
});
