import React, { useState, useEffect } from 'react';
import Map from './Map';
import { HealthStatus, RoadFeature, DrainageNode, DrainageEdge, Scenario } from './types';

export default function App() {
  const [backendHealth, setBackendHealth] = useState<HealthStatus | null>(null);
  const [backendError, setBackendError] = useState<string | null>(null);

  const [roads, setRoads] = useState<RoadFeature[]>([]);
  const [drainageNodes, setDrainageNodes] = useState<DrainageNode[]>([]);
  const [drainageEdges, setDrainageEdges] = useState<DrainageEdge[]>([]);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);

  const [rainfall, setRainfall] = useState<number>(80);
  const [forecastHorizon, setForecastHorizon] = useState<number>(1);
  const [isSimulating, setIsSimulating] = useState<boolean>(false);
  const [selectedRoadId, setSelectedRoadId] = useState<string | null>(null);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);

  // Fetch initial data on mount
  useEffect(() => {
    // Health check
    fetch('http://localhost:8000/health')
      .then((res) => res.json())
      .then((data) => setBackendHealth(data))
      .catch(() => setBackendError('Backend Offline — Start uvicorn server at localhost:8000'));

    // Roads GeoJSON
    fetch('http://localhost:8000/roads')
      .then((res) => res.json())
      .then((data) => setRoads(data.features || []))
      .catch((err) => console.error('Failed to load roads:', err));

    // Drainage Network
    fetch('http://localhost:8000/drainage')
      .then((res) => res.json())
      .then((data) => {
        setDrainageNodes(data.nodes || []);
        setDrainageEdges(data.edges || []);
      })
      .catch((err) => console.error('Failed to load drainage network:', err));

    // Scenarios
    fetch('http://localhost:8000/scenarios')
      .then((res) => res.json())
      .then((data) => setScenarios(data || []))
      .catch((err) => console.error('Failed to load scenarios:', err));
  }, []);

  const runSimulationPlaceholder = () => {
    setIsSimulating(true);
    setTimeout(() => {
      setIsSimulating(false);
    }, 1000);
  };

  const selectedRoad = roads.find((r) => r.properties.id === selectedRoadId);
  const selectedNode = drainageNodes.find((n) => n.id === selectedNodeId);

  return (
    <div className="flex flex-col h-screen w-screen bg-slate-900 text-slate-100 overflow-hidden select-none">
      {/* TOP BAR */}
      <header className="h-14 bg-slate-950 border-b border-slate-800 px-6 flex items-center justify-between shrink-0 z-20">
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

            {/* Scenario Description Cards */}
            {scenarios.length > 0 && (
              <div className="mb-6">
                <label className="text-xs text-slate-400 block mb-2 font-medium">Preset Scenarios</label>
                <div className="space-y-1.5 text-xs font-mono">
                  {scenarios.map((sc) => (
                    <button
                      key={sc.id}
                      onClick={() => setRainfall(sc.rainfall_mm_hr)}
                      className={`w-full p-2 text-left rounded border transition ${
                        rainfall === sc.rainfall_mm_hr
                          ? 'bg-slate-800 border-blue-500 text-white'
                          : 'bg-slate-900/60 border-slate-800/80 text-slate-400 hover:bg-slate-800'
                      }`}
                    >
                      <div className="font-bold">{sc.name} ({sc.rainfall_mm_hr} mm/hr)</div>
                      <div className="text-[10px] text-slate-500 mt-0.5">{sc.description}</div>
                    </button>
                  ))}
                </div>
              </div>
            )}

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
                  setSelectedRoadId(null);
                  setSelectedNodeId(null);
                }}
                className="w-full py-2 bg-slate-800 hover:bg-slate-700 text-slate-400 text-xs rounded transition"
              >
                Reset Defaults
              </button>
            </div>
          </div>
        </aside>

        {/* CENTER GIS MAP AREA */}
        <main className="flex-1 bg-slate-950 relative">
          <Map
            roads={roads}
            drainageNodes={drainageNodes}
            drainageEdges={drainageEdges}
            onRoadClick={(id) => {
              setSelectedRoadId(id);
              setSelectedNodeId(null);
            }}
            onNodeClick={(id) => {
              setSelectedNodeId(id);
              setSelectedRoadId(null);
            }}
          />
        </main>

        {/* RIGHT INFORMATION PANEL */}
        <aside className="w-80 bg-slate-950/90 border-l border-slate-800 p-4 flex flex-col gap-4 z-10 shrink-0 text-xs overflow-y-auto">
          <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider border-b border-slate-800 pb-2">
            System Status
          </h2>
          <div className="space-y-2.5 font-mono">
            <div className="bg-slate-900 p-2.5 rounded border border-slate-800 flex justify-between">
              <span className="text-slate-400">Rainfall:</span>
              <span className="font-bold text-white">{rainfall} mm/hr</span>
            </div>
            <div className="bg-slate-900 p-2.5 rounded border border-slate-800 flex justify-between">
              <span className="text-slate-400">Forecast Horizon:</span>
              <span className="font-bold text-white">{forecastHorizon} hr</span>
            </div>
            <div className="bg-slate-900 p-2.5 rounded border border-slate-800 flex justify-between">
              <span className="text-slate-400">Pilot Area Roads:</span>
              <span className="font-bold text-slate-200">{roads.length}</span>
            </div>
            <div className="bg-slate-900 p-2.5 rounded border border-slate-800 flex justify-between">
              <span className="text-slate-400">Drainage Nodes:</span>
              <span className="font-bold text-slate-200">{drainageNodes.length} ({drainageEdges.length} pipes)</span>
            </div>
            <div className="bg-slate-900 p-2.5 rounded border border-slate-800 flex justify-between">
              <span className="text-slate-400">Max Predicted Depth:</span>
              <span className="font-bold text-amber-400">-- cm</span>
            </div>
          </div>

          <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider border-b border-slate-800 pb-2 pt-2">
            Inspector Panel
          </h2>
          {selectedRoad ? (
            <div className="bg-slate-900 p-3 rounded border border-blue-500/50 space-y-2 font-mono">
              <div className="font-bold text-blue-400 text-sm border-b border-slate-800 pb-1">
                Road: {selectedRoad.properties.name}
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Road ID:</span>
                <span className="text-slate-200">{selectedRoad.properties.id}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Length:</span>
                <span className="text-slate-200">{selectedRoad.properties.length_m} m</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Avg Elevation:</span>
                <span className="text-slate-200">{selectedRoad.properties.elevation_avg_m} m</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Flood Depth:</span>
                <span className="font-bold text-amber-400">{selectedRoad.properties.flood_depth_cm ?? 0} cm</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Risk Level:</span>
                <span className="font-bold text-emerald-400">{selectedRoad.properties.risk_level ?? 'LOW'}</span>
              </div>
            </div>
          ) : selectedNode ? (
            <div className="bg-slate-900 p-3 rounded border border-sky-500/50 space-y-2 font-mono">
              <div className="font-bold text-sky-400 text-sm border-b border-slate-800 pb-1">
                Node: {selectedNode.id}
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Type:</span>
                <span className="text-slate-200 uppercase">{selectedNode.type}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Elevation:</span>
                <span className="text-slate-200">{selectedNode.elevation_m} m</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Design Capacity:</span>
                <span className="text-slate-200">{selectedNode.capacity_m3_hr} m³/hr</span>
              </div>
            </div>
          ) : (
            <div className="bg-slate-900/60 p-3 rounded border border-slate-800/80 text-slate-400 text-[11px] leading-relaxed">
              Click any road segment or drainage node on the map to inspect properties.
            </div>
          )}
        </aside>
      </div>

      {/* BOTTOM ROUTING PANEL */}
      <footer className="h-16 bg-slate-950 border-t border-slate-800 px-6 flex items-center justify-between shrink-0 text-xs font-mono z-20">
        <div className="flex items-center gap-4">
          <span className="text-slate-400 font-semibold uppercase tracking-wider text-[11px]">Routing Panel:</span>
          <div className="flex items-center gap-2">
            <span className="text-slate-500">Source:</span>
            <select className="bg-slate-900 border border-slate-800 rounded px-2 py-1 text-slate-300 text-xs focus:outline-none focus:border-blue-500">
              {roads.map((r) => (
                <option key={r.properties.id} value={r.properties.id}>
                  {r.properties.name} ({r.properties.id})
                </option>
              ))}
            </select>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-slate-500">Destination:</span>
            <select className="bg-slate-900 border border-slate-800 rounded px-2 py-1 text-slate-300 text-xs focus:outline-none focus:border-blue-500">
              {roads.slice().reverse().map((r) => (
                <option key={r.properties.id} value={r.properties.id}>
                  {r.properties.name} ({r.properties.id})
                </option>
              ))}
            </select>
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
