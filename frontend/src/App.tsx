import React, { useState, useEffect } from 'react';

interface HealthStatus {
  status: string;
  version: string;
}

export default function App() {
  const [backendHealth, setBackendHealth] = useState<HealthStatus | null>(null);
  const [backendError, setBackendError] = useState<string | null>(null);

  const [rainfall, setRainfall] = useState<number>(80);
  const [forecastHorizon, setForecastHorizon] = useState<number>(1);
  const [isSimulating, setIsSimulating] = useState<boolean>(false);

  useEffect(() => {
    fetch('http://localhost:8000/health')
      .then((res) => res.json())
      .then((data) => setBackendHealth(data))
      .catch((err) => setBackendError('Backend Offline — Start uvicorn server at localhost:8000'));
  }, []);

  const runSimulationPlaceholder = () => {
    setIsSimulating(true);
    setTimeout(() => {
      setIsSimulating(false);
    }, 1000);
  };

  return (
    <div className="flex flex-col h-screen w-screen bg-slate-900 text-slate-100 overflow-hidden select-none">
      {/* TOP BAR */}
      <header className="h-14 bg-slate-950 border-b border-slate-800 px-6 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-3">
          <div className="w-3 h-3 rounded-full bg-blue-500 animate-pulse" />
          <h1 className="font-bold text-lg tracking-wide text-white">Urban Flood Nowcasting</h1>
          <span className="text-xs bg-slate-800 text-slate-400 px-2.5 py-1 rounded border border-slate-700 font-mono">
            Drainage + Rainfall Coupling | 0–3 Hr Forecast
          </span>
        </div>
        <div className="flex items-center gap-4 text-xs font-mono">
          <div className="flex items-center gap-2">
            <span className="text-slate-400">Status:</span>
            {backendHealth ? (
              <span className="text-emerald-400 font-semibold bg-emerald-950/60 border border-emerald-800/80 px-2 py-0.5 rounded">
                PROTOTYPE SIMULATION MODE (API Online v{backendHealth.version})
              </span>
            ) : (
              <span className="text-rose-400 font-semibold bg-rose-950/60 border border-rose-800/80 px-2 py-0.5 rounded">
                {backendError || 'Connecting...'}
              </span>
            )}
          </div>
        </div>
      </header>

      {/* MAIN CONTAINER */}
      <div className="flex flex-1 overflow-hidden relative">
        {/* LEFT CONTROL PANEL */}
        <aside className="w-80 bg-slate-950/90 border-r border-slate-800 p-4 flex flex-col gap-6 z-10 shrink-0 overflow-y-auto">
          <div>
            <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-4 border-b border-slate-800 pb-2">
              Simulation Controls
            </h2>

            {/* Rainfall Slider */}
            <div className="space-y-3 mb-6">
              <div className="flex justify-between items-center text-xs">
                <label className="text-slate-300 font-medium">Rainfall Intensity</label>
                <span className="font-mono text-blue-400 font-bold text-sm">{rainfall} mm/hr</span>
              </div>
              <input
                type="range"
                min="0"
                max="150"
                value={rainfall}
                onChange={(e) => setRainfall(Number(e.target.value))}
                className="w-full h-2 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-blue-500"
              />
              <div className="flex justify-between text-[10px] text-slate-500 font-mono">
                <span>0 mm/hr</span>
                <span>75 mm/hr</span>
                <span>150 mm/hr</span>
              </div>
            </div>

            {/* Quick Presets */}
            <div className="mb-6">
              <label className="text-xs text-slate-400 block mb-2 font-medium">Quick Scenario Presets</label>
              <div className="grid grid-cols-4 gap-1.5 font-mono text-xs">
                {[20, 50, 80, 120].map((val) => (
                  <button
                    key={val}
                    onClick={() => setRainfall(val)}
                    className={`py-1.5 rounded text-center transition ${
                      rainfall === val
                        ? 'bg-blue-600 text-white font-bold shadow'
                        : 'bg-slate-800 hover:bg-slate-700 text-slate-300'
                    }`}
                  >
                    {val}
                  </button>
                ))}
              </div>
            </div>

            {/* Forecast Horizon */}
            <div className="mb-6">
              <label className="text-xs text-slate-400 block mb-2 font-medium">Forecast Horizon</label>
              <div className="grid grid-cols-4 gap-1 font-mono text-xs">
                {[0, 1, 2, 3].map((hr) => (
                  <button
                    key={hr}
                    onClick={() => setForecastHorizon(hr)}
                    className={`py-1.5 rounded transition ${
                      forecastHorizon === hr
                        ? 'bg-slate-700 text-white font-bold border border-slate-500'
                        : 'bg-slate-800/60 text-slate-400 hover:bg-slate-800'
                    }`}
                  >
                    {hr} {hr === 1 ? 'Hour' : 'Hours'}
                  </button>
                ))}
              </div>
            </div>

            {/* Action Buttons */}
            <div className="space-y-2 pt-2">
              <button
                onClick={runSimulationPlaceholder}
                disabled={isSimulating}
                className="w-full py-2.5 bg-blue-600 hover:bg-blue-500 disabled:bg-slate-700 text-white font-semibold text-sm rounded shadow flex items-center justify-center gap-2 transition"
              >
                {isSimulating ? (
                  <>
                    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    <span>Simulating Flood...</span>
                  </>
                ) : (
                  <span>RUN SIMULATION</span>
                )}
              </button>
              <button
                onClick={() => {
                  setRainfall(80);
                  setForecastHorizon(1);
                }}
                className="w-full py-2 bg-slate-800 hover:bg-slate-700 text-slate-400 text-xs rounded transition"
              >
                Reset Defaults
              </button>
            </div>
          </div>
        </aside>

        {/* CENTER MAP AREA (Placeholder for Leaflet in Phase 2) */}
        <main className="flex-1 bg-slate-900 relative flex items-center justify-center">
          <div className="text-center p-8 border border-dashed border-slate-700 rounded-xl bg-slate-950/40 backdrop-blur max-w-md">
            <div className="w-12 h-12 rounded-full bg-blue-950/80 text-blue-400 flex items-center justify-center mx-auto mb-4 text-2-xl">
              🗺️
            </div>
            <h3 className="text-lg font-semibold text-white mb-2">Leaflet GIS Map Container</h3>
            <p className="text-sm text-slate-400 mb-4">
              Center: Mumbai Kurla (19.07° N, 72.87° E)
            </p>
            <p className="text-xs text-slate-500 font-mono">
              Phase 1 Scaffold Ready — Map visualization will render here in Phase 2.
            </p>
          </div>

          {/* Map Legend Overlay Placeholder */}
          <div className="absolute bottom-6 right-6 bg-slate-950/90 border border-slate-800 p-3 rounded shadow-lg text-xs font-mono flex gap-4">
            <div className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-emerald-500" /> LOW (&lt;5cm)</div>
            <div className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-yellow-500" /> MEDIUM (5-15cm)</div>
            <div className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-orange-500" /> HIGH (15-30cm)</div>
            <div className="flex items-center gap-1.5"><span className="w-3 h-3 rounded-full bg-red-500" /> CRITICAL (&gt;30cm)</div>
          </div>
        </main>

        {/* RIGHT INFORMATION PANEL */}
        <aside className="w-72 bg-slate-950/90 border-l border-slate-800 p-4 flex flex-col gap-4 z-10 shrink-0 text-xs">
          <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider border-b border-slate-800 pb-2">
            System Status
          </h2>
          <div className="space-y-3 font-mono">
            <div className="bg-slate-900 p-2.5 rounded border border-slate-800 flex justify-between">
              <span className="text-slate-400">Rainfall:</span>
              <span className="font-bold text-white">{rainfall} mm/hr</span>
            </div>
            <div className="bg-slate-900 p-2.5 rounded border border-slate-800 flex justify-between">
              <span className="text-slate-400">Forecast Horizon:</span>
              <span className="font-bold text-white">{forecastHorizon} hr</span>
            </div>
            <div className="bg-slate-900 p-2.5 rounded border border-slate-800 flex justify-between">
              <span className="text-slate-400">Max Predicted Depth:</span>
              <span className="font-bold text-amber-400">-- cm</span>
            </div>
            <div className="bg-slate-900 p-2.5 rounded border border-slate-800 flex justify-between">
              <span className="text-slate-400">High-Risk Roads:</span>
              <span className="font-bold text-slate-300">--</span>
            </div>
            <div className="bg-slate-900 p-2.5 rounded border border-slate-800 flex justify-between">
              <span className="text-slate-400">Overloaded Nodes:</span>
              <span className="font-bold text-slate-300">--</span>
            </div>
          </div>

          <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider border-b border-slate-800 pb-2 pt-2">
            Road Inspector
          </h2>
          <div className="bg-slate-900/60 p-3 rounded border border-slate-800/80 text-slate-400 text-[11px] leading-relaxed">
            Click any road segment on the map to inspect predicted flood depth, drainage condition, and recommended action.
          </div>
        </aside>
      </div>

      {/* BOTTOM ROUTING PANEL */}
      <footer className="h-16 bg-slate-950 border-t border-slate-800 px-6 flex items-center justify-between shrink-0 text-xs font-mono">
        <div className="flex items-center gap-4">
          <span className="text-slate-400 font-semibold uppercase tracking-wider text-[11px]">Routing Panel:</span>
          <div className="flex items-center gap-2">
            <span className="text-slate-500">Source:</span>
            <input
              type="text"
              readOnly
              value="Pilot Road 03"
              className="bg-slate-900 border border-slate-800 rounded px-2 py-1 text-slate-300 w-32 text-xs"
            />
          </div>
          <div className="flex items-center gap-2">
            <span className="text-slate-500">Destination:</span>
            <input
              type="text"
              readOnly
              value="Pilot Road 18"
              className="bg-slate-900 border border-slate-800 rounded px-2 py-1 text-slate-300 w-32 text-xs"
            />
          </div>
          <button className="bg-emerald-700 hover:bg-emerald-600 text-white font-semibold px-3 py-1 rounded transition text-xs">
            FIND FLOOD-SAFE ROUTE
          </button>
        </div>
        <div className="text-slate-500 text-[11px]">
          Flood-aware routing comparison enabled in Phase 6.
        </div>
      </footer>
    </div>
  );
}
