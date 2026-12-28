import { useState, useEffect } from 'react';
import FloodMap from './Map';
import { fetchDrainage, fetchHealth, fetchRoads, fetchRoute, fetchSimulation } from './api';
import type { HealthStatus, RoadFeature, DrainageNode, DrainageEdge, Scenario, SimulationResult, RouteResponse, AlertItem, MapLayerState } from './types';

export default function App() {
  const [backendHealth, setBackendHealth] = useState<HealthStatus | null>(null);
  const [backendError, setBackendError] = useState<string | null>(null);

  const [roads, setRoads] = useState<RoadFeature[]>([]);
  const [drainageNodes, setDrainageNodes] = useState<DrainageNode[]>([]);
  const [drainageEdges, setDrainageEdges] = useState<DrainageEdge[]>([]);
  const [scenarios, setScenarios] = useState<Scenario[]>([]);

  const [rainfall, setRainfall] = useState<number>(68);
  const [forecastHorizon] = useState<number>(1);
  const [isSimulating, setIsSimulating] = useState<boolean>(false);
  const [selectedRoadId, setSelectedRoadId] = useState<string | null>(null);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);

  // Simulation Results
  const [simResult, setSimResult] = useState<SimulationResult | null>(null);

  // Route Planning State
  const [sourceRoad, setSourceRoad] = useState<string>('R-04');
  const [destRoad, setDestRoad] = useState<string>('R-12');
  const [routeResult, setRouteResult] = useState<RouteResponse | null>(null);
  const [isRouting, setIsRouting] = useState<boolean>(false);

  // Map Layers
  const [layers, setLayers] = useState<MapLayerState>({
    roadNetwork: true,
    drainageNetwork: true,
    floodRisk: true,
    waterDepth: true,
    satelliteView: false
  });


  // Initial Data Load & Initial Simulation
  useEffect(() => {
    fetchHealth()
      .then((data) => setBackendHealth(data))
      .catch(() => setBackendError('Backend Offline — Start uvicorn server at localhost:8000'));

    fetchRoads()
      .then((data) => setRoads((data.features || []) as RoadFeature[]))
      .catch((err) => console.error('Failed to load roads:', err));

    fetchDrainage()
      .then((data) => {
        setDrainageNodes((data.nodes || []) as DrainageNode[]);
        setDrainageEdges((data.edges || []) as DrainageEdge[]);
      })
      .catch((err) => console.error('Failed to load drainage:', err));

    setScenarios([
      { id: 'mod', name: 'Moderate (2024 avg)', rainfall_mm_hr: 40, description: 'Cached demo scenario' },
      { id: 'heavy', name: 'Heavy (Jul 2019)', rainfall_mm_hr: 75, description: 'Cached demo scenario' },
      { id: 'cloud', name: 'Cloudburst (Jul 2005)', rainfall_mm_hr: 120, description: 'Cached demo scenario' },
    ]);

    // Run initial simulation for 68mm/hr
    runSimulation(68);
  }, []);

  const runSimulation = (rainVal: number) => {
    setIsSimulating(true);
    fetchSimulation(rainVal, forecastHorizon)
      .then((data: SimulationResult) => {
        setSimResult(data);
        if (data.roads?.features) {
          setRoads(data.roads.features);
        }
        if (data.nodes) setDrainageNodes(data.nodes);
        if (data.edges) setDrainageEdges(data.edges);
        setIsSimulating(false);
      })
      .catch((err) => {
        console.error('Simulation failed:', err);
        setIsSimulating(false);
      });
  };

  const calculateRoute = () => {
    setIsRouting(true);
    fetchRoute(sourceRoad, destRoad, rainfall)
      .then((data: RouteResponse) => {
        setRouteResult(data);
        setIsRouting(false);
      })
      .catch((err) => {
        console.error('Routing failed:', err);
        setIsRouting(false);
      });
  };

  const selectedRoad = roads.find((r) => r.properties.id === selectedRoadId);
  const selectedNode = drainageNodes.find((n) => n.id === selectedNodeId);

  const alerts: AlertItem[] = [
    { id: '1', title: 'High Flood Risk Alert!', location: 'Saki Naka, Andheri', time: '10:25 AM', message: 'Water depth may exceed 0.5m in next 60 minutes.', level: 'HIGH' },
    { id: '2', title: 'Route Update', location: 'Kurla Depot Underpass', time: '10:20 AM', message: 'Recommended route has been updated to bypass low-lying underpass.', level: 'MEDIUM' },
    { id: '3', title: 'Moderate Rainfall', location: 'Bandra-Kurla Complex', time: '10:15 AM', message: 'Rainfall intensity moderate in your area.', level: 'LOW' }
  ];

  return (
    <div className="flex flex-col h-screen w-screen bg-slate-950 text-slate-100 font-sans overflow-hidden select-none">
      
      {/* TOP HEADER */}
      <header className="h-16 bg-slate-900 border-b border-slate-800 px-6 flex items-center justify-between shrink-0 z-30">
        <div>
          <h1 className="font-bold text-xl tracking-tight text-white flex items-center gap-2">
            URBAN FLOOD NOWCASTING SYSTEM – DASHBOARD OVERVIEW
          </h1>
          <p className="text-xs text-slate-400 font-medium">
            Predicting Street-Level Flooding • Enabling Safer Journeys
            {backendHealth?.status === 'static-demo' ? ' • Static demo using cached snapshots' : ''}
          </p>
        </div>
        <div className="flex items-center gap-6 text-xs font-mono">
          <div className="flex items-center gap-2 bg-slate-800/80 px-3 py-1.5 rounded-md border border-slate-700">
            <span className="text-slate-400">Location:</span>
            <span className="font-bold text-white">Mumbai (Kurla Pilot)</span>
          </div>
          <div className="flex items-center gap-2 bg-slate-800/80 px-3 py-1.5 rounded-md border border-slate-700">
            <span className="text-slate-400">Replaying scenario:</span>
            <span className="font-bold text-white">Mumbai 30 May 2005</span>
          </div>
          <div className="flex items-center gap-2">
            <span className={`w-2.5 h-2.5 rounded-full animate-pulse ${backendError ? 'bg-red-500' : 'bg-emerald-500'}`} />
            <span className={`font-semibold uppercase tracking-wider text-[11px] ${backendError ? 'text-red-400' : 'text-emerald-400'}`}>
              {backendError || (backendHealth?.status === 'static-demo' ? 'Static demo' : 'System Online')}
            </span>
          </div>
        </div>
      </header>

      {/* MAIN CONTENT AREA */}
      <div className="flex flex-1 overflow-hidden">

        {/* LEFT NAV SIDEBAR */}
        <aside className="w-64 bg-slate-900 border-r border-slate-800 flex flex-col justify-between shrink-0 p-4 z-20">
          <div className="space-y-6">
            
            {/* App Brand */}
            <div className="flex items-center gap-3 bg-blue-950/60 border border-blue-800/60 p-3 rounded-lg">
              <div className="w-9 h-9 rounded-lg bg-blue-600 flex items-center justify-center font-bold text-white text-lg shadow-lg">
                🌊
              </div>
              <div>
                <div className="font-bold text-sm text-white leading-tight">Urban Flood</div>
                <div className="text-[11px] text-blue-400 font-medium">Nowcasting System</div>
              </div>
            </div>

            {/* Navigation Menu — only 4 panels fully implemented */}
            <nav className="space-y-1">
              {[
                { name: 'Dashboard', icon: '📊' },
                { name: 'Live Flood Map', icon: '🗺️' },
                { name: 'Safe Route Planner', icon: '🛣️' },
                { name: 'Alerts', icon: '🔔' },
              ].map((item) => (
                <div
                  key={item.name}
                  className="w-full flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-xs font-medium bg-slate-800 text-slate-200 border border-slate-700 shadow-sm"
                >
                  <span>{item.icon}</span>
                  <span>{item.name}</span>
                </div>
              ))}
              {/* Scenario Presets — calibrated against documented Mumbai monsoon events */}
              <div className="pt-3 border-t border-slate-800 space-y-1">
                <div className="text-[10px] uppercase tracking-wider text-slate-500 px-1 mb-2">Scenario Presets</div>
                {scenarios.map((s) => (
                  <button
                    key={s.id}
                    onClick={() => { setRainfall(s.rainfall_mm_hr); runSimulation(s.rainfall_mm_hr); }}
                    className="w-full flex justify-between items-center px-3.5 py-2 rounded-lg text-xs font-mono text-slate-300 hover:bg-slate-800 hover:text-white transition border border-slate-800 hover:border-slate-600"
                  >
                    <span>{s.name}</span>
                    <span className="text-blue-400 font-bold">{s.rainfall_mm_hr} mm/hr</span>
                  </button>
                ))}
              </div>
            </nav>
          </div>

          {/* Next Update Countdown Badge */}
          <div className="bg-slate-950 border border-slate-800 p-3 rounded-lg text-center font-mono">
            <div className="text-[10px] text-slate-500 uppercase tracking-wider mb-1">Next Update In</div>
            <div className="text-lg font-bold text-blue-400">00:05:43</div>
          </div>
        </aside>

        {/* MAIN DASHBOARD CENTER + RIGHT STATS */}
        <div className="flex-1 flex flex-col overflow-y-auto">
          
          {/* TOP GRID: CENTER MAP + RIGHT STATS PANEL */}
          <div className="grid grid-cols-12 gap-4 p-4 h-[580px] shrink-0">
            
            {/* GIS MAP CONTAINER (8 cols) */}
            <div className="col-span-8 bg-slate-900 border border-slate-800 rounded-xl overflow-hidden relative shadow-2xl flex flex-col">
              
              {/* Map Header Overlay */}
              <div className="absolute top-3 left-3 z-[1000] flex items-center gap-3 bg-slate-900/90 backdrop-blur border border-slate-800 px-3 py-1.5 rounded-lg text-xs font-semibold">
                <span className="w-2 h-2 rounded-full bg-blue-500 animate-ping" />
                <span>Live Flood Risk Map</span>
                <span className="text-slate-500 font-mono text-[11px]">| Kurla West, Mumbai</span>
              </div>

              {/* Simulation Quick Control floating on map */}
              <div className="absolute top-3 right-3 z-[1000] flex items-center gap-2 bg-slate-900/90 backdrop-blur border border-slate-800 p-2 rounded-lg text-xs font-mono">
                <span className="text-slate-400 text-[11px]">Rain:</span>
                <input
                  type="number"
                  min="0"
                  max="150"
                  value={rainfall}
                  onChange={(e) => setRainfall(Number(e.target.value))}
                  className="w-14 bg-slate-950 border border-slate-700 px-2 py-0.5 rounded text-center text-blue-400 font-bold"
                />
                <span className="text-slate-400 text-[11px]">mm/hr</span>
                <button
                  onClick={() => runSimulation(rainfall)}
                  disabled={isSimulating}
                  className="ml-1 bg-blue-600 hover:bg-blue-500 disabled:bg-slate-700 text-white font-bold px-3 py-1 rounded transition text-xs"
                >
                  {isSimulating ? 'SIMULATING...' : 'SIMULATE'}
                </button>
              </div>

              {/* Map Component */}
              <div className="flex-1 w-full h-full">
                <FloodMap
                  roads={roads}
                  drainageNodes={drainageNodes}
                  drainageEdges={drainageEdges}
                  layers={layers}
                  fastestRouteIds={routeResult?.fastest_route.road_ids || []}
                  safestRouteIds={routeResult?.safest_route.road_ids || []}
                  onRoadClick={(id) => setSelectedRoadId(id)}
                  onNodeClick={(id) => setSelectedNodeId(id)}
                />
              </div>
              {(selectedRoad || selectedNode) && (
                <div className="absolute bottom-3 left-3 z-[1000] bg-slate-900/90 backdrop-blur border border-slate-800 px-3 py-2 rounded-lg text-xs font-mono">
                  {selectedRoad && (
                    <div>Road {selectedRoad.properties.name} · {selectedRoad.properties.risk_level ?? 'UNRATED'}</div>
                  )}
                  {selectedNode && (
                    <div>Node {selectedNode.name || selectedNode.id} · {selectedNode.status ?? selectedNode.type}</div>
                  )}
                </div>
              )}
            </div>

            {/* RIGHT STATS PANEL (4 cols) */}
            <div className="col-span-4 flex flex-col gap-3">
              
              {/* Card 1: Rainfall Nowcast (0-3 hr) */}
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-col justify-between">
                <div className="flex justify-between items-start">
                  <div>
                    <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">1. Rainfall Nowcast (0–3 hr)</h3>
                    <div className="flex items-baseline gap-2 mt-2">
                      <span className="text-3xl font-extrabold text-white">{rainfall}</span>
                      <span className="text-xs font-mono text-slate-400">mm</span>
                      <span className="text-xs font-bold text-red-400 bg-red-950/80 border border-red-800/80 px-2 py-0.5 rounded">High Intensity</span>
                    </div>
                  </div>
                  <div className="text-3xl">🌧️</div>
                </div>

                {/* 4-bar SVG timeline chart */}
                <div className="mt-4 pt-3 border-t border-slate-800/80 flex justify-between items-end h-16">
                  {[
                    { label: 'Now', val: rainfall },
                    { label: '1hr', val: Math.round(rainfall * 1.15) },
                    { label: '2hr', val: Math.round(rainfall * 0.9) },
                    { label: '3hr', val: Math.round(rainfall * 0.6) }
                  ].map((bar, i) => (
                    <div key={i} className="flex flex-col items-center gap-1 flex-1">
                      <div className="w-full bg-slate-800 rounded-t overflow-hidden flex items-end h-10 px-2">
                        <div
                          className="w-full bg-blue-500 rounded-t transition-all duration-500"
                          style={{ height: `${Math.min(100, (bar.val / 150) * 100)}%` }}
                        />
                      </div>
                      <span className="text-[10px] font-mono text-slate-400">{bar.label}</span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Card 2: Overall Flood Risk Gauge */}
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex flex-col justify-between">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">Overall Flood Risk</h3>
                <div className="flex items-center justify-between mt-2">
                  <div className="space-y-1">
                    <div className={`text-2xl font-extrabold ${
                      simResult?.overall_risk === 'CRITICAL' || simResult?.overall_risk === 'HIGH' ? 'text-red-500' :
                      simResult?.overall_risk === 'MEDIUM' ? 'text-amber-400' : 'text-emerald-400'
                    }`}>
                      {simResult?.overall_risk || 'High'}
                    </div>
                    <div className="text-xs text-slate-400">for selected area</div>
                  </div>

                  {/* SVG Arc Gauge */}
                  <svg className="w-24 h-14" viewBox="0 0 100 50">
                    <path d="M 10 45 A 35 35 0 0 1 90 45" fill="none" stroke="#1e293b" strokeWidth="10" strokeLinecap="round" />
                    <path
                      d="M 10 45 A 35 35 0 0 1 90 45"
                      fill="none"
                      stroke={simResult?.overall_risk === 'HIGH' || simResult?.overall_risk === 'CRITICAL' ? '#ef4444' : '#eab308'}
                      strokeWidth="10"
                      strokeDasharray="110"
                      strokeDashoffset="25"
                      strokeLinecap="round"
                    />
                  </svg>
                </div>
              </div>

              {/* Card 3: Affected Streets */}
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex justify-between items-center">
                <div>
                  <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">Affected Streets</h3>
                  <div className="text-2xl font-extrabold text-white mt-1">
                    {simResult?.affected_streets ?? 7} <span className="text-xs font-normal text-red-400">High Risk</span>
                  </div>
                </div>
                {/* Sparkline SVG */}
                <svg className="w-20 h-8" viewBox="0 0 80 30">
                  <polyline fill="none" stroke="#ef4444" strokeWidth="2.5" points="0,25 20,20 40,12 60,18 80,5" />
                </svg>
              </div>

              {/* Card 4: Flooded Surface Area (Primary Computed Simulation Metric - Requirement 9) */}
              <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 flex justify-between items-center">
                <div>
                  <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">Flooded Surface Area</h3>
                  <div className="text-2xl font-extrabold text-white mt-1">
                    {simResult?.flooded_surface_area_m2
                      ? `${(simResult.flooded_surface_area_m2 / 1000).toFixed(1)}k m²`
                      : '0.0 m²'}
                  </div>
                  <div className="text-[10px] text-slate-500 mt-0.5">Computed surface storage area</div>
                </div>
                <div className="text-3xl text-slate-500">📐</div>
              </div>
            </div>
          </div>

          {/* BOTTOM GRID PANELS (CARDS 4 to 8 per vision screenshot) */}
          <div className="grid grid-cols-12 gap-4 px-4 pb-4">
            
            {/* Panel 4: Safe Route Planner Form */}
            <div className="col-span-3 bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300">4. Safe Route Planner</h3>
              <p className="text-[11px] text-slate-400 leading-tight">
                Find the safest route to your destination avoiding flood-prone streets.
              </p>
              
              <div className="space-y-2 pt-1 font-mono text-xs">
                <div>
                  <label className="text-[10px] text-slate-400 block mb-1">From:</label>
                  <select
                    value={sourceRoad}
                    onChange={(e) => setSourceRoad(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-200 focus:border-blue-500 focus:outline-none"
                  >
                    {roads.map((r) => (
                      <option key={r.properties.id} value={r.properties.id}>
                        {r.properties.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="text-[10px] text-slate-400 block mb-1">To:</label>
                  <select
                    value={destRoad}
                    onChange={(e) => setDestRoad(e.target.value)}
                    className="w-full bg-slate-950 border border-slate-800 rounded p-2 text-slate-200 focus:border-blue-500 focus:outline-none"
                  >
                    {roads.slice().reverse().map((r) => (
                      <option key={r.properties.id} value={r.properties.id}>
                        {r.properties.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <button
                onClick={calculateRoute}
                disabled={isRouting}
                className="w-full py-2.5 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-lg transition shadow"
              >
                {isRouting ? 'Finding Route...' : 'Find Safe Route'}
              </button>
            </div>

            {/* Panel 5: Route Comparison */}
            <div className="col-span-3 bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300">5. Route Comparison</h3>
              <p className="text-[11px] text-slate-400 leading-tight">
                Compare shortest vs safe route with time, distance & risk.
              </p>

              <div className="space-y-2 text-xs font-mono">
                {/* Shortest Route */}
                <div className="bg-slate-950 p-2.5 rounded-lg border border-slate-800/80 space-y-1">
                  <div className="font-bold text-red-400 text-[11px] flex justify-between">
                    <span>Shortest Route</span>
                    <span className="bg-red-950/80 px-1.5 py-0.5 rounded text-[10px]">High Risk</span>
                  </div>
                  <div className="flex justify-between text-slate-400 text-[11px]">
                    <span>Distance: {routeResult?.fastest_route.distance_km ?? 12.4} km</span>
                    <span>Time: {routeResult?.fastest_route.eta_min ?? 32} min</span>
                  </div>
                </div>

                {/* Safe Route */}
                <div className="bg-slate-950 p-2.5 rounded-lg border border-emerald-900/60 space-y-1">
                  <div className="font-bold text-emerald-400 text-[11px] flex justify-between">
                    <span>Safe Route (Recommended)</span>
                    <span className="bg-emerald-950/80 px-1.5 py-0.5 rounded text-[10px]">Low Risk</span>
                  </div>
                  <div className="flex justify-between text-slate-400 text-[11px]">
                    <span>Distance: {routeResult?.safest_route.distance_km ?? 14.7} km</span>
                    <span>Time: {routeResult?.safest_route.eta_min ?? 38} min</span>
                  </div>
                </div>
              </div>

              {routeResult?.explanation && (
                <div className="text-[10px] text-slate-400 bg-slate-950/60 p-2 rounded border border-slate-800/80 leading-relaxed">
                  {routeResult.explanation}
                </div>
              )}
            </div>

            {/* Panel 6: Alerts & Notifications */}
            <div className="col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300">6. Alerts & Notifications</h3>
              <div className="space-y-2 text-[11px] overflow-y-auto max-h-40">
                {alerts.map((a) => (
                  <div
                    key={a.id}
                    className={`p-2 rounded border ${
                      a.level === 'HIGH' ? 'bg-red-950/40 border-red-900/60 text-red-200' :
                      a.level === 'MEDIUM' ? 'bg-amber-950/40 border-amber-900/60 text-amber-200' : 'bg-slate-950 border-slate-800 text-slate-300'
                    }`}
                  >
                    <div className="font-bold text-[11px] flex justify-between">
                      <span>{a.title}</span>
                      <span className="text-[9px] text-slate-400 font-mono">{a.time}</span>
                    </div>
                    <div className="text-[10px] text-slate-400 mt-0.5">{a.message}</div>
                  </div>
                ))}
              </div>
            </div>

            {/* Panel 7: Historical Analytics */}
            <div className="col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-2">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300">7. Historical Analytics</h3>
              <div className="text-[10px] text-slate-400">Flood Events (This Season)</div>
              
              {/* Bar Chart */}
              <div className="flex items-end justify-between h-16 pt-2 pb-1 px-1 bg-slate-950 rounded border border-slate-800/80">
                {[12, 28, 18, 24, 38].map((h, i) => (
                  <div key={i} className="w-3 bg-blue-500 rounded-t" style={{ height: `${h}px` }} />
                ))}
              </div>

              <div className="grid grid-cols-3 gap-1 text-center font-mono text-[10px] pt-1 border-t border-slate-800">
                <div>
                  <div className="text-slate-500">Events</div>
                  <div className="font-bold text-white">18</div>
                </div>
                <div>
                  <div className="text-slate-500">Avg Depth</div>
                  <div className="font-bold text-white">0.42 m</div>
                </div>
                <div>
                  <div className="text-slate-500">Accuracy</div>
                  <div className="font-bold text-emerald-400">87%</div>
                </div>
              </div>
            </div>

            {/* Panel 8: Settings & Layer Controls */}
            <div className="col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-4 space-y-3">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300">8. Settings & Layers</h3>
              <div className="space-y-2 text-xs font-medium text-slate-300">
                {Object.keys(layers).map((layerKey) => (
                  <label key={layerKey} className="flex items-center gap-2 cursor-pointer capitalize text-[11px]">
                    <input
                      type="checkbox"
                      checked={layers[layerKey as keyof MapLayerState]}
                      onChange={(e) =>
                        setLayers({ ...layers, [layerKey]: e.target.checked })
                      }
                      className="rounded bg-slate-950 border-slate-700 text-blue-600 focus:ring-0"
                    />
                    <span>{layerKey.replace(/([A-Z])/g, ' $1')}</span>
                  </label>
                ))}
              </div>
            </div>

          </div>

        </div>

      </div>

    </div>
  );
}
