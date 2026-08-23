import React from 'react';
import { MapContainer, TileLayer, Polyline, CircleMarker, Popup, Tooltip, Marker, Rectangle } from 'react-leaflet';
import L from 'leaflet';
import type { RoadFeature, DrainageNode, DrainageEdge, MapLayerState } from './types';

interface MapProps {
  roads: RoadFeature[];
  drainageNodes: DrainageNode[];
  drainageEdges: DrainageEdge[];
  layers?: MapLayerState;
  fastestRouteIds?: string[];
  safestRouteIds?: string[];
  onRoadClick?: (roadId: string) => void;
  onNodeClick?: (nodeId: string) => void;
}

// Custom HTML DivIcon for street depth markers (e.g., "0.45 m")
const createDepthIcon = (depthM: number, risk: string) => {
  const badgeBg = risk === 'CRITICAL' ? 'bg-red-600 border-red-400' :
                  risk === 'HIGH'     ? 'bg-orange-600 border-orange-400' :
                  risk === 'MEDIUM'   ? 'bg-yellow-600 border-yellow-400' : 'bg-emerald-600 border-emerald-400';

  return L.divIcon({
    className: 'custom-depth-marker',
    html: `
      <div className="flex items-center gap-1.5 px-2 py-1 bg-slate-900/95 border ${badgeBg} rounded-full shadow-lg text-white font-mono text-[11px] font-bold whitespace-nowrap transform -translate-x-1/2 -translate-y-full">
        <span className="w-2 h-2 rounded-full bg-red-400 animate-ping"></span>
        <span>${depthM.toFixed(2)} m</span>
      </div>
    `,
    iconSize: [60, 24],
    iconAnchor: [30, 24]
  });
};

export default function FloodMap({
  roads,
  drainageNodes,
  drainageEdges,
  layers = { roadNetwork: true, drainageNetwork: true, floodRisk: true, waterDepth: true, satelliteView: false },
  fastestRouteIds = [],
  safestRouteIds = [],
  onRoadClick,
  onNodeClick
}: MapProps) {
  const center: [number, number] = [19.07, 72.87];

  const nodeMap = new Map<string, [number, number]>();
  drainageNodes.forEach((node) => {
    nodeMap.set(node.id, [node.lat, node.lon]);
  });

  const getRoadColor = (roadId: string, risk?: string) => {
    if (safestRouteIds.includes(roadId)) return '#22c55e';   // Bright Green
    if (fastestRouteIds.includes(roadId)) return '#ef4444';  // Bright Red
    if (!layers.floodRisk) return '#64748b';

    switch (risk) {
      case 'CRITICAL': return '#dc2626'; // Deep Red
      case 'HIGH':     return '#f97316'; // Vivid Orange
      case 'MEDIUM':   return '#eab308'; // Amber Yellow
      case 'LOW':      return '#22c55e'; // Green
      default:         return '#64748b';
    }
  };

  const getNodeColor = (node: DrainageNode) => {
    if (node.status === 'OVER_CAPACITY') return '#ef4444';
    if (node.status === 'HIGH_UTILIZATION') return '#f97316';
    if (node.status === 'WARNING') return '#eab308';
    if (node.type === 'outfall') return '#a855f7';
    return '#0284c7';
  };

  const tileUrl = layers.satelliteView
    ? 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
    : 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';

  return (
    <div className="w-full h-full relative z-0">
      <MapContainer
        center={center}
        zoom={15}
        scrollWheelZoom={true}
        className="w-full h-full bg-slate-950"
      >
        <TileLayer
          attribution='&copy; OpenStreetMap &copy; Esri'
          url={tileUrl}
        />

        {/* Prototype Simulation Domain Boundary Overlay (Requirement 10) */}
        <Rectangle
          bounds={[[19.050, 72.858], [19.082, 72.882]]}
          pathOptions={{
            color: '#3b82f6',
            weight: 2,
            dashArray: '6, 6',
            fillColor: '#3b82f6',
            fillOpacity: 0.04
          }}
        />

        {/* 1. Neutral Base Road Network (Requirement 6 - Thin neutral base lines) */}
        {layers.roadNetwork && roads.map((road) => {
          const positions: [number, number][] = road.geometry.coordinates.map(([lon, lat]) => [lat, lon]);
          return (
            <Polyline
              key={`base-${road.properties.id}`}
              positions={positions}
              pathOptions={{
                color: '#475569',
                weight: 3,
                opacity: 0.4
              }}
            />
          );
        })}

        {/* 2. Flood Risk & Active Route Overlay (Requirement 6 - Thicker colored segments) */}
        {layers.floodRisk && roads.map((road) => {
          const positions: [number, number][] = road.geometry.coordinates.map(([lon, lat]) => [lat, lon]);
          const color = getRoadColor(road.properties.id, road.properties.risk_level);
          const isRoute = safestRouteIds.includes(road.properties.id) || fastestRouteIds.includes(road.properties.id);

          return (
            <Polyline
              key={`risk-${road.properties.id}`}
              positions={positions}
              pathOptions={{
                color: color,
                weight: isRoute ? 8 : 6,
                opacity: 0.85,
                dashArray: isRoute && fastestRouteIds.includes(road.properties.id) ? '8, 8' : undefined
              }}
              eventHandlers={{
                click: () => onRoadClick && onRoadClick(road.properties.id)
              }}
            >
              <Tooltip sticky>
                <div className="font-mono text-xs">
                  <strong>{road.properties.name}</strong> ({road.properties.id})
                  <br />
                  Class: {road.properties.road_class || 'COLLECTOR'} | Width: {road.properties.effective_width_m || 14}m
                  <br />
                  Elev: {road.properties.elevation_avg_m}m | Length: {road.properties.length_m}m
                  {road.properties.flood_depth_cm !== undefined && (
                    <div>Depth: <span className="font-bold text-amber-400">{road.properties.flood_depth_cm} cm</span></div>
                  )}
                  {road.properties.risk_level && (
                    <div>Risk: <span className="font-bold">{road.properties.risk_level}</span></div>
                  )}
                </div>
              </Tooltip>
            </Polyline>
          );
        })}

        {/* 3. Drainage Edges (Requirement 3 - Exact node-to-node dashed lines) */}
        {layers.drainageNetwork && drainageEdges.map((edge) => {
          const fromCoords = nodeMap.get(edge.from_node);
          const toCoords = nodeMap.get(edge.to_node);
          if (!fromCoords || !toCoords) return null;

          return (
            <Polyline
              key={edge.id}
              positions={[fromCoords, toCoords]}
              pathOptions={{
                color: '#38bdf8',
                weight: 2,
                dashArray: '4, 6',
                opacity: 0.8
              }}
            >
              <Tooltip sticky>
                <div className="font-mono text-xs">
                  <strong>Drainage Pipe {edge.id}</strong> ({edge.from_node} &rarr; {edge.to_node})
                  <br />
                  Dia: {edge.diameter_m}m | Capacity: {edge.capacity_m3_hr} m³/hr
                </div>
              </Tooltip>
            </Polyline>
          );
        })}

        {/* 4. Drainage Nodes (Requirement 6 & 7 - Small markers + Backend Inspector) */}
        {layers.drainageNetwork && drainageNodes.map((node) => {
          const color = getNodeColor(node);

          // Find connected drainage edges
          const connectedEdgeIds = drainageEdges
            .filter(e => e.from_node === node.id || e.to_node === node.id)
            .map(e => e.id);

          // Snapped roads
          const connectedRoads = node.snapped_road_ids
            ? roads.filter(r => node.snapped_road_ids?.includes(r.properties.id)).map(r => r.properties.name)
            : [];

          const utilPct = node.utilization_ratio !== undefined ? (node.utilization_ratio * 100).toFixed(1) : '0.0';

          return (
            <CircleMarker
              key={node.id}
              center={[node.lat, node.lon]}
              radius={node.type === 'outfall' ? 7 : 5}
              pathOptions={{
                fillColor: color,
                fillOpacity: 0.95,
                color: '#ffffff',
                weight: 1.5
              }}
              eventHandlers={{
                click: () => onNodeClick && onNodeClick(node.id)
              }}
            >
              <Popup className="node-inspector-popup">
                <div className="font-sans text-xs p-1 min-w-[220px]">
                  <div className="flex items-center justify-between border-b pb-1 mb-2">
                    <span className="font-bold font-mono text-sm text-slate-900">{node.id}</span>
                    <span className={`text-[10px] font-bold px-2 py-0.5 rounded text-white ${
                      node.status === 'OVER_CAPACITY' ? 'bg-red-600' :
                      node.type === 'outfall'          ? 'bg-purple-600' :
                      node.status === 'WARNING'        ? 'bg-amber-600' : 'bg-sky-600'
                    }`}>
                      {node.status || node.type.toUpperCase()}
                    </span>
                  </div>

                  <div className="font-semibold text-slate-800 mb-1">{node.name || `Node ${node.id}`}</div>

                  <div className="grid grid-cols-2 gap-x-2 gap-y-1 font-mono text-[11px] bg-slate-100 p-2 rounded text-slate-700 mb-2">
                    <div>Type: <span className="font-bold text-slate-900">{node.type}</span></div>
                    <div>Elevation: <span className="font-bold text-slate-900">{node.elevation_m}m</span></div>
                    <div>Catchment: <span className="font-bold text-slate-900">50,000 m²</span></div>
                    <div>Capacity: <span className="font-bold text-slate-900">{node.capacity_m3_hr} m³/h</span></div>
                    <div>Inflow: <span className="font-bold text-slate-900">{node.inflow_m3_hr ? Math.round(node.inflow_m3_hr) : 0} m³/h</span></div>
                    <div>Outflow: <span className="font-bold text-slate-900">{node.outflow_m3_hr ? Math.round(node.outflow_m3_hr) : 0} m³/h</span></div>
                    <div>Overflow: <span className="font-bold text-red-600">{node.overflow_m3_hr ? Math.round(node.overflow_m3_hr) : 0} m³/h</span></div>
                    <div>Utilized: <span className="font-bold text-slate-900">{utilPct}%</span></div>
                  </div>

                  {connectedRoads.length > 0 && (
                    <div className="text-[10px] text-slate-600 mb-1">
                      <strong>Snapped Roads:</strong> {connectedRoads.join(', ')}
                    </div>
                  )}

                  {connectedEdgeIds.length > 0 && (
                    <div className="text-[10px] text-slate-600">
                      <strong>Connected Pipes:</strong> {connectedEdgeIds.join(', ')}
                    </div>
                  )}
                </div>
              </Popup>
            </CircleMarker>
          );
        })}

        {/* 4. Depth Callout Markers */}
        {layers.waterDepth && roads.map((road) => {
          const depthCm = road.properties.flood_depth_cm || 0;
          if (depthCm < 15) return null; // Show depth markers for Medium+ risk roads

          const coords = road.geometry.coordinates;
          const mid = coords[Math.floor(coords.length / 2)];
          const midLatLon: [number, number] = [mid[1], mid[0]];
          const depthM = depthCm / 100;
          const risk = road.properties.risk_level || 'LOW';

          return (
            <Marker
              key={`marker-${road.properties.id}`}
              position={midLatLon}
              icon={createDepthIcon(depthM, risk)}
            />
          );
        })}
      </MapContainer>

      {/* Floating Risk Legend (Bottom-Left per vision UI) */}
      <div className="absolute bottom-4 left-4 bg-slate-900/90 backdrop-blur border border-slate-800 p-3 rounded-lg shadow-xl text-xs font-sans z-[1000]">
        <div className="font-bold text-slate-300 mb-2 text-[11px] uppercase tracking-wider">Flood Risk Level</div>
        <div className="space-y-1.5 text-[11px] font-medium">
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-emerald-500" />
            <span className="text-slate-300">Low (0 – 0.15 m)</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-amber-500" />
            <span className="text-slate-300">Medium (0.15 – 0.30 m)</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-orange-500" />
            <span className="text-slate-300">High (0.30 – 0.60 m)</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-red-600 animate-pulse" />
            <span className="text-slate-300">Severe (&gt; 0.60 m)</span>
          </div>
        </div>
      </div>

      {/* Prototype Simulation Domain Disclaimer Overlay (Requirement 10) */}
      <div className="absolute bottom-4 right-4 z-[1000] bg-slate-900/95 backdrop-blur border border-blue-800/80 px-3 py-2 rounded-lg text-[11px] font-sans text-blue-300 max-w-xs shadow-xl">
        <div className="font-bold flex items-center gap-1.5 text-white text-xs">
          <span className="w-2.5 h-2.5 rounded-full bg-blue-400 animate-pulse"></span>
          <span>Prototype Simulation Domain</span>
        </div>
        <div className="text-[10px] text-slate-400 mt-1 leading-tight">
          Only the highlighted prototype catchment (~0.75 km²) is hydraulically simulated. Surrounding map is for GIS context.
        </div>
      </div>
    </div>
  );
}
