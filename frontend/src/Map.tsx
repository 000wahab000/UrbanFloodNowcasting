import React from 'react';
import { MapContainer, TileLayer, Polyline, CircleMarker, Popup, Tooltip } from 'react-leaflet';
import { RoadFeature, DrainageNode, DrainageEdge } from './types';

interface MapProps {
  roads: RoadFeature[];
  drainageNodes: DrainageNode[];
  drainageEdges: DrainageEdge[];
  onRoadClick?: (roadId: string) => void;
  onNodeClick?: (nodeId: string) => void;
}

export default function Map({ roads, drainageNodes, drainageEdges, onRoadClick, onNodeClick }: MapProps) {
  // Map center: Mumbai Kurla pilot area
  const center: [number, number] = [19.07, 72.87];

  // Map node ID to coordinates for drawing drainage edge polylines
  const nodeMap = new Map<string, [number, number]>();
  drainageNodes.forEach((node) => {
    nodeMap.set(node.id, [node.lat, node.lon]);
  });

  const getRoadColor = (risk?: string) => {
    switch (risk) {
      case 'CRITICAL': return '#ef4444'; // Red
      case 'HIGH':     return '#f97316'; // Orange
      case 'MEDIUM':   return '#eab308'; // Yellow
      case 'LOW':      return '#22c55e'; // Green
      default:         return '#64748b'; // Slate gray default
    }
  };

  const getNodeColor = (node: DrainageNode) => {
    if (node.status === 'OVER_CAPACITY') return '#ef4444';
    if (node.status === 'HIGH_UTILIZATION') return '#f97316';
    if (node.status === 'WARNING') return '#eab308';
    if (node.type === 'outfall') return '#a855f7'; // Purple for outfalls
    return '#0284c7'; // Deep blue for normal manhole/inlet
  };

  return (
    <div className="w-full h-full relative z-0">
      <MapContainer
        center={center}
        zoom={15}
        scrollWheelZoom={true}
        className="w-full h-full bg-slate-950"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          className="map-tiles-dark"
        />

        {/* 1. Drainage Edges (Dashed Lines) */}
        {drainageEdges.map((edge) => {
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
                dashArray: '4, 8',
                opacity: 0.7
              }}
            >
              <Tooltip sticky>
                <div className="font-mono text-xs">
                  <strong>Pipe {edge.id}</strong> ({edge.from_node} &rarr; {edge.to_node})
                  <br />
                  Dia: {edge.diameter_m}m | Capacity: {edge.capacity_m3_hr} m³/hr
                </div>
              </Tooltip>
            </Polyline>
          );
        })}

        {/* 2. Road Network (Solid Polylines) */}
        {roads.map((road) => {
          // Convert GeoJSON [lon, lat] coordinates to Leaflet [lat, lon]
          const positions: [number, number][] = road.geometry.coordinates.map(([lon, lat]) => [lat, lon]);
          const color = getRoadColor(road.properties.risk_level);

          return (
            <Polyline
              key={road.properties.id}
              positions={positions}
              pathOptions={{
                color: color,
                weight: 6,
                opacity: 0.85
              }}
              eventHandlers={{
                click: () => onRoadClick && onRoadClick(road.properties.id)
              }}
            >
              <Tooltip sticky>
                <div className="font-mono text-xs">
                  <strong>{road.properties.name}</strong> ({road.properties.id})
                  <br />
                  Elev: {road.properties.elevation_avg_m}m | Length: {road.properties.length_m}m
                  {road.properties.risk_level && (
                    <div>Risk: <span className="font-bold">{road.properties.risk_level}</span></div>
                  )}
                </div>
              </Tooltip>
            </Polyline>
          );
        })}

        {/* 3. Drainage Nodes (Circle Markers) */}
        {drainageNodes.map((node) => {
          const color = getNodeColor(node);

          return (
            <CircleMarker
              key={node.id}
              center={[node.lat, node.lon]}
              radius={node.type === 'outfall' ? 8 : 6}
              pathOptions={{
                fillColor: color,
                fillOpacity: 0.9,
                color: '#ffffff',
                weight: 1.5
              }}
              eventHandlers={{
                click: () => onNodeClick && onNodeClick(node.id)
              }}
            >
              <Popup>
                <div className="font-mono text-xs">
                  <h4 className="font-bold text-slate-800 border-b pb-1 mb-1">{node.id} ({node.type.toUpperCase()})</h4>
                  <div>Latitude: {node.lat}</div>
                  <div>Longitude: {node.lon}</div>
                  <div>Elevation: {node.elevation_m}m</div>
                  <div>Design Capacity: {node.capacity_m3_hr} m³/hr</div>
                </div>
              </Popup>
            </CircleMarker>
          );
        })}
      </MapContainer>

      {/* Legend Overlay */}
      <div className="absolute bottom-6 right-6 bg-slate-950/90 border border-slate-800 p-3 rounded shadow-lg text-xs font-mono flex flex-col gap-2 z-[1000] pointer-events-auto">
        <div className="font-bold text-slate-300 border-b border-slate-800 pb-1 mb-1">MAP LEGEND</div>
        <div className="flex items-center gap-2"><span className="w-4 h-1.5 bg-slate-500 rounded" /> Normal Road</div>
        <div className="flex items-center gap-2"><span className="w-4 h-0.5 border-t border-dashed border-sky-400" /> Drainage Pipe</div>
        <div className="flex items-center gap-2"><span className="w-3 h-3 rounded-full bg-sky-600 border border-white" /> Manhole / Inlet</div>
        <div className="flex items-center gap-2"><span className="w-3 h-3 rounded-full bg-purple-500 border border-white" /> Outfall</div>
      </div>
    </div>
  );
}
