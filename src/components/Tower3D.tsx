import React, { useMemo, useRef, useState } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { Html, Line, OrbitControls, RoundedBox } from '@react-three/drei';
import * as THREE from 'three';
import {
  AlertTriangle,
  Camera,
  ExternalLink,
  Eye,
  EyeOff,
  Layers,
  ShieldAlert,
} from 'lucide-react';
import {
  COMPONENTS,
  ComponentId,
  LAYER_META,
  WIRING_CONNECTIONS,
  WiringLayer,
} from '../data/buildData';

type CameraPresetId = 'full' | 'mobo' | 'gpu' | 'psu-shift' | 'top';

interface CameraPreset {
  id: CameraPresetId;
  label: string;
  position: [number, number, number];
  target: [number, number, number];
}

const CAMERA_PRESETS: CameraPreset[] = [
  { id: 'full', label: 'Full Tower', position: [4.6, 2.1, 6.2], target: [0, 0, 0] },
  { id: 'mobo', label: 'Motherboard', position: [-0.2, 0.7, 4.2], target: [-0.2, 0.4, -0.5] },
  { id: 'gpu', label: 'GPU & 12V-2x6', position: [1.8, -0.1, 3.6], target: [-0.1, -0.35, 0.2] },
  {
    id: 'psu-shift',
    label: 'SHIFT PSU (Rear)',
    position: [-2.6, -0.9, -4.6],
    target: [-0.9, -1.45, -0.4],
  },
  { id: 'top', label: 'Top Clearance', position: [0.2, 6.4, 1.4], target: [0, 0, 0] },
];

interface CameraRigProps {
  preset: CameraPreset;
  presetVersion: number;
}

const CameraRig: React.FC<CameraRigProps> = ({ preset, presetVersion }) => {
  const { camera } = useThree();
  const controlsRef = useRef<any>(null);
  const animating = useRef(false);
  const desiredPos = useMemo(() => new THREE.Vector3(...preset.position), [preset]);
  const desiredTarget = useMemo(() => new THREE.Vector3(...preset.target), [preset]);

  React.useEffect(() => {
    animating.current = true;
  }, [presetVersion]);

  useFrame((_, delta) => {
    if (!animating.current) return;
    const step = Math.min(1, delta * 5);
    camera.position.lerp(desiredPos, step);
    if (controlsRef.current) {
      controlsRef.current.target.lerp(desiredTarget, step);
      controlsRef.current.update();
    }
    if (camera.position.distanceTo(desiredPos) < 0.04) {
      animating.current = false;
    }
  });

  return (
    <OrbitControls
      ref={controlsRef}
      enableDamping
      dampingFactor={0.08}
      minDistance={2.2}
      maxDistance={12}
      onStart={() => {
        animating.current = false;
      }}
    />
  );
};

interface SpinningFanProps {
  position: [number, number, number];
  rotation?: [number, number, number];
  radius?: number;
  color?: string;
  rgbRing?: boolean;
}

const SpinningFan: React.FC<SpinningFanProps> = ({
  position,
  rotation = [0, 0, 0],
  radius = 0.56,
  color = '#1e293b',
  rgbRing = false,
}) => {
  const bladesRef = useRef<THREE.Group>(null);
  useFrame((_, delta) => {
    if (bladesRef.current) {
      bladesRef.current.rotation.z -= delta * 2.8;
    }
  });

  return (
    <group position={position} rotation={rotation}>
      <mesh>
        <torusGeometry args={[radius, 0.06, 12, 32]} />
        <meshStandardMaterial
          color={rgbRing ? '#06b6d4' : color}
          emissive={rgbRing ? '#06b6d4' : '#000000'}
          emissiveIntensity={rgbRing ? 0.55 : 0}
          roughness={0.4}
          metalness={0.2}
        />
      </mesh>
      <group ref={bladesRef}>
        <mesh rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[radius * 0.24, radius * 0.24, 0.08, 16]} />
          <meshStandardMaterial color="#334155" roughness={0.4} />
        </mesh>
        {[0, 1, 2, 3, 4, 5, 6].map((i) => (
          <mesh
            key={i}
            rotation={[0, 0, (i * Math.PI * 2) / 7]}
            position={[
              Math.cos((i * Math.PI * 2) / 7) * radius * 0.52,
              Math.sin((i * Math.PI * 2) / 7) * radius * 0.52,
              0,
            ]}
          >
            <boxGeometry args={[radius * 0.55, 0.11, 0.025]} />
            <meshStandardMaterial
              color={rgbRing ? '#67e8f9' : '#475569'}
              transparent={rgbRing}
              opacity={rgbRing ? 0.85 : 1}
              roughness={0.35}
            />
          </mesh>
        ))}
      </group>
    </group>
  );
};

interface TowerSceneProps {
  selectedId: ComponentId;
  onSelect: (id: ComponentId) => void;
  explode: number;
  showGlass: boolean;
  showLabels: boolean;
  showWires: boolean;
  activeLayers: Record<WiringLayer, boolean>;
  theme: 'dark' | 'light';
}

const TowerScene: React.FC<TowerSceneProps> = ({
  selectedId,
  onSelect,
  explode,
  showGlass,
  showLabels,
  showWires,
  activeLayers,
  theme,
}) => {
  const e = explode;
  const isDark = theme === 'dark';

  const highlight = (id: ComponentId, base: string) =>
    selectedId === id ? COMPONENTS[id].accentColor : base;

  const emissiveIntensity = (id: ComponentId) => (selectedId === id ? 0.35 : 0.04);

  return (
    <group>
      {/* Lighting */}
      <ambientLight intensity={isDark ? 0.65 : 0.95} />
      <directionalLight position={[6, 8, 6]} intensity={isDark ? 1.2 : 1.35} />
      <directionalLight position={[-6, -2, -5]} intensity={0.55} color="#38bdf8" />
      <pointLight position={[0, 1.5, 2]} intensity={0.5} color="#e0f2fe" />

      {/* Floor blueprint grid */}
      <gridHelper
        args={[14, 28, isDark ? '#1e3a5f' : '#cbd5e1', isDark ? '#0f2038' : '#e2e8f0']}
        position={[0, -2.4, 0]}
      />

      {/* FRACTAL DESIGN NORTH CHALK WHITE TG CHASSIS (4.47 L x 4.69 H x 2.15 W) */}
      <group
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('case');
        }}
      >
        {/* Bottom base */}
        <RoundedBox args={[4.47, 0.14, 2.15]} radius={0.03} position={[0, -2.27, 0]}>
          <meshStandardMaterial color="#e8edf2" roughness={0.45} metalness={0.15} />
        </RoundedBox>
        {/* Top mesh panel */}
        <RoundedBox args={[4.47, 0.12, 2.15]} radius={0.03} position={[0, 2.28, 0]}>
          <meshStandardMaterial color="#e8edf2" roughness={0.45} metalness={0.15} />
        </RoundedBox>
        {/* Rear frame */}
        <RoundedBox args={[0.12, 4.5, 2.15]} radius={0.02} position={[-2.18, 0, 0]}>
          <meshStandardMaterial color="#dce3ec" roughness={0.5} metalness={0.2} />
        </RoundedBox>
        {/* Motherboard tray (offset slightly toward rear-right Z = -0.78) */}
        <mesh position={[-0.1, 0.2, -0.78]}>
          <boxGeometry args={[3.9, 4.2, 0.06]} />
          <meshStandardMaterial color="#d4dce6" roughness={0.6} metalness={0.25} />
        </mesh>
        {/* PSU Shroud Basement */}
        <mesh position={[-0.3, -1.48, 0.08]}>
          <boxGeometry args={[3.7, 0.06, 1.85]} />
          <meshStandardMaterial color="#e2e8f0" roughness={0.5} metalness={0.2} />
        </mesh>
        {/* Iconic Fractal North Oak Wooden Front Slats */}
        <group position={[2.22, 0, 0]}>
          {[-0.84, -0.63, -0.42, -0.21, 0, 0.21, 0.42, 0.63, 0.84].map((zOff, idx) => (
            <RoundedBox
              key={idx}
              args={[0.14, 4.35, 0.11]}
              radius={0.02}
              position={[0, 0, zOff]}
            >
              <meshStandardMaterial color="#b07d4f" roughness={0.72} metalness={0.05} />
            </RoundedBox>
          ))}
        </group>

        {/* Tempered Glass Side Panel (Toggleable, explodes forward) */}
        {showGlass && (
          <mesh position={[0, 0, 1.07 + e * 1.4]}>
            <boxGeometry args={[4.3, 4.35, 0.04]} />
            <meshPhysicalMaterial
              color="#dbeafe"
              transparent
              opacity={0.14}
              roughness={0.08}
              metalness={0.1}
              depthWrite={false}
            />
          </mesh>
        )}
      </group>

      {/* 2x FRACTAL ASPECT 14 PWM FRONT INTAKE FANS */}
      <group
        position={[1.88 + e * 0.7, 0.25, 0.05]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('fans');
        }}
      >
        <SpinningFan
          position={[0, 0.78, 0]}
          rotation={[0, Math.PI / 2, 0]}
          radius={0.62}
          color={highlight('fans', '#334155')}
        />
        <SpinningFan
          position={[0, -0.68, 0]}
          rotation={[0, Math.PI / 2, 0]}
          radius={0.62}
          color={highlight('fans', '#334155')}
        />
        {showLabels && (
          <Html position={[0.1, 1.55, 0]} center distanceFactor={9}>
            <div className="badge standard">2× Aspect 14 PWM</div>
          </Html>
        )}
      </group>

      {/* MSI MAG X870E TOMAHAWK WIFI MOTHERBOARD (2.44 W x 3.05 H) */}
      <group
        position={[-0.38, 0.36, -0.66 + e * 0.15]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('motherboard');
        }}
      >
        <RoundedBox args={[2.44, 3.05, 0.07]} radius={0.02}>
          <meshStandardMaterial
            color={selectedId === 'motherboard' ? '#134e4a' : '#111827'}
            emissive={highlight('motherboard', '#0f172a')}
            emissiveIntensity={emissiveIntensity('motherboard')}
            roughness={0.55}
            metalness={0.35}
          />
        </RoundedBox>
        {/* VRM & Rear I/O Heatsink */}
        <RoundedBox args={[0.42, 1.25, 0.26]} radius={0.03} position={[-0.96, 0.78, 0.14]}>
          <meshStandardMaterial color="#1f2937" roughness={0.35} metalness={0.65} />
        </RoundedBox>
        {/* Top VRM Heatsink */}
        <RoundedBox args={[1.05, 0.28, 0.22]} radius={0.03} position={[-0.2, 1.28, 0.12]}>
          <meshStandardMaterial color="#1f2937" roughness={0.35} metalness={0.65} />
        </RoundedBox>
        {/* X870E Chipset Heatsink */}
        <RoundedBox args={[0.72, 0.78, 0.14]} radius={0.03} position={[0.68, -0.78, 0.08]}>
          <meshStandardMaterial color="#1e293b" roughness={0.3} metalness={0.7} />
        </RoundedBox>
        {/* Highlighted ATX_PWR1 24-pin header */}
        <mesh position={[1.14, 0.25, 0.08]}>
          <boxGeometry args={[0.1, 0.62, 0.12]} />
          <meshStandardMaterial color="#ef4444" emissive="#ef4444" emissiveIntensity={0.35} />
        </mesh>
        {/* Highlighted CPU_PWR1/2 dual 8-pin headers */}
        <mesh position={[-0.65, 1.44, 0.08]}>
          <boxGeometry args={[0.46, 0.1, 0.12]} />
          <meshStandardMaterial color="#ef4444" emissive="#ef4444" emissiveIntensity={0.35} />
        </mesh>
        {/* Armored PCI_E1 Slot */}
        <mesh position={[-0.18, -0.58, 0.07]}>
          <boxGeometry args={[1.5, 0.1, 0.1]} />
          <meshStandardMaterial color="#94a3b8" metalness={0.85} roughness={0.2} />
        </mesh>

        {showLabels && (
          <Html position={[-0.75, 1.65, 0.2]} center distanceFactor={9}>
            <div className="badge standard">MAG X870E Tomahawk</div>
          </Html>
        )}
      </group>

      {/* AMD RYZEN 7 9850X3D (Socket AM5) */}
      <group
        position={[-0.55, 0.84, -0.56 + e * 0.45]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('cpu');
        }}
      >
        <RoundedBox args={[0.42, 0.42, 0.06]} radius={0.015}>
          <meshStandardMaterial
            color={highlight('cpu', '#cbd5e1')}
            emissive="#f97316"
            emissiveIntensity={selectedId === 'cpu' ? 0.55 : 0.12}
            metalness={0.7}
            roughness={0.25}
          />
        </RoundedBox>
        {showLabels && e > 0.15 && (
          <Html position={[0, 0.36, 0.1]} center distanceFactor={9}>
            <div className="badge caution">Ryzen 7 9850X3D (AM5)</div>
          </Html>
        )}
      </group>

      {/* SAMSUNG 970 EVO PLUS 1TB NVME (in M2_1) */}
      <group
        position={[-0.45, 0.04, -0.56 + e * 0.55]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('ssd');
        }}
      >
        <RoundedBox args={[0.84, 0.23, 0.05]} radius={0.01}>
          <meshStandardMaterial
            color={highlight('ssd', '#6b21a8')}
            emissive="#a855f7"
            emissiveIntensity={selectedId === 'ssd' ? 0.6 : 0.2}
            roughness={0.35}
          />
        </RoundedBox>
        {showLabels && (
          <Html position={[0, 0.24, 0.1]} center distanceFactor={9}>
            <div className="badge standard">M2_1 • 970 EVO Plus</div>
          </Html>
        )}
      </group>

      {/* APACER AS2280P4 256GB NVME (in M2_4) */}
      <group
        position={[-0.45, -0.82, -0.56 + e * 0.55]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('ssd2');
        }}
      >
        <RoundedBox args={[0.84, 0.23, 0.05]} radius={0.01}>
          <meshStandardMaterial
            color={highlight('ssd2', '#581c87')}
            emissive="#a855f7"
            emissiveIntensity={selectedId === 'ssd2' ? 0.6 : 0.18}
            roughness={0.35}
          />
        </RoundedBox>
        {showLabels && e > 0.1 && (
          <Html position={[0, -0.24, 0.1]} center distanceFactor={9}>
            <div className="badge standard">M2_4 • Apacer AS2280P4</div>
          </Html>
        )}
      </group>

      {/* CORSAIR VENGEANCE RGB DDR5 (2x16GB in DIMMA2 + DIMMB2) */}
      <group
        position={[0.25, 0.84, -0.44 + e * 0.65]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('ram');
        }}
      >
        {[0, 0.19].map((xOff, i) => (
          <group key={i} position={[xOff, 0, 0]}>
            <RoundedBox args={[0.075, 1.34, 0.38]} radius={0.01}>
              <meshStandardMaterial
                color={selectedId === 'ram' ? '#0284c7' : '#1e293b'}
                roughness={0.35}
                metalness={0.5}
              />
            </RoundedBox>
            {/* Top RGB lightbar */}
            <mesh position={[0, 0, 0.2]}>
              <boxGeometry args={[0.06, 1.3, 0.04]} />
              <meshStandardMaterial
                color="#38bdf8"
                emissive="#38bdf8"
                emissiveIntensity={0.85}
              />
            </mesh>
          </group>
        ))}
        {showLabels && (
          <Html position={[0.1, 0.88, 0.25]} center distanceFactor={9}>
            <div className="badge standard">32GB DDR5 (A2/B2)</div>
          </Html>
        )}
      </group>

      {/* THERMALRIGHT PHANTOM SPIRIT 120 SE ARGB (1.25 x 1.10 x 1.54) */}
      <group
        position={[-0.55, 0.84, 0.16 + e * 1.05]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('cooler');
        }}
      >
        {/* Dual Fin Towers */}
        <RoundedBox args={[0.42, 1.24, 1.36]} radius={0.03} position={[-0.32, 0, 0]}>
          <meshStandardMaterial
            color={highlight('cooler', '#94a3b8')}
            metalness={0.78}
            roughness={0.28}
          />
        </RoundedBox>
        <RoundedBox args={[0.42, 1.24, 1.36]} radius={0.03} position={[0.32, 0, 0]}>
          <meshStandardMaterial
            color={highlight('cooler', '#94a3b8')}
            metalness={0.78}
            roughness={0.28}
          />
        </RoundedBox>
        {/* Front ARGB Fan (shifted slightly +Y for 45mm RAM clearance) */}
        <SpinningFan
          position={[0.62, 0.08, 0]}
          rotation={[0, Math.PI / 2, 0]}
          radius={0.54}
          rgbRing
        />
        {/* Middle ARGB Fan */}
        <SpinningFan
          position={[0, 0, 0]}
          rotation={[0, Math.PI / 2, 0]}
          radius={0.54}
          rgbRing
        />
        {showLabels && (
          <Html position={[0, 0.92, 0.45]} center distanceFactor={9}>
            <div className="badge standard">Phantom Spirit 120 SE</div>
          </Html>
        )}
      </group>

      {/* MSI GEFORCE RTX 5070 TI GAMING TRIO OC (3.38 L x 0.50 H x 1.40 W) */}
      <group
        position={[-0.12, -0.32 - e * 0.25, 0.08 + e * 0.95]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('gpu');
        }}
      >
        <RoundedBox args={[3.38, 0.5, 1.36]} radius={0.04}>
          <meshStandardMaterial
            color={selectedId === 'gpu' ? '#365314' : '#18181b'}
            emissive={highlight('gpu', '#18181b')}
            emissiveIntensity={emissiveIntensity('gpu')}
            roughness={0.35}
            metalness={0.65}
          />
        </RoundedBox>
        {/* RGB Accent Strip on side of GPU */}
        <mesh position={[0.2, 0.05, 0.69]}>
          <boxGeometry args={[2.1, 0.06, 0.02]} />
          <meshStandardMaterial color="#84cc16" emissive="#84cc16" emissiveIntensity={0.9} />
        </mesh>
        {/* Highlighted 16-pin 12V-2x6 Power Port */}
        <mesh position={[0.38, 0.08, 0.69]}>
          <boxGeometry args={[0.22, 0.14, 0.08]} />
          <meshStandardMaterial color="#ef4444" emissive="#ef4444" emissiveIntensity={0.85} />
        </mesh>
        {/* Anti-sag support pillar */}
        <mesh position={[1.38, -0.68, 0.25]}>
          <cylinderGeometry args={[0.04, 0.06, 0.88, 12]} />
          <meshStandardMaterial color="#64748b" metalness={0.7} roughness={0.3} />
        </mesh>
        {showLabels && (
          <Html position={[0.38, 0.42, 0.72]} center distanceFactor={9}>
            <div className="badge critical">RTX 5070 Ti • 12V-2x6</div>
          </Html>
        )}
      </group>

      {/* CORSAIR RM750x SHIFT PSU (1.60 L x 0.86 H x 1.50 W) */}
      <group
        position={[-1.18, -1.82 - e * 0.35, -0.05 - e * 0.75]}
        onClick={(ev) => {
          ev.stopPropagation();
          onSelect('psu');
        }}
      >
        <RoundedBox args={[1.6, 0.86, 1.5]} radius={0.03}>
          <meshStandardMaterial
            color={selectedId === 'psu' ? '#7f1d1d' : '#18181b'}
            emissive={highlight('psu', '#000000')}
            emissiveIntensity={emissiveIntensity('psu')}
            roughness={0.45}
            metalness={0.4}
          />
        </RoundedBox>
        {/* Signature SIDE-MOUNTED Type 5 Connector Bay (facing -Z rear side panel!) */}
        <mesh position={[0.1, 0, -0.76]}>
          <boxGeometry args={[1.15, 0.56, 0.05]} />
          <meshStandardMaterial color="#ef4444" emissive="#ef4444" emissiveIntensity={0.45} />
        </mesh>
        {showLabels && (
          <Html position={[0, -0.62, -0.82]} center distanceFactor={9}>
            <div className="badge critical">RM750x SHIFT (Side Type-5 Ports)</div>
          </Html>
        )}
      </group>

      {/* 3D COLOR-CODED WIRING ROUTES */}
      {showWires &&
        e < 0.35 &&
        WIRING_CONNECTIONS.filter((w) => activeLayers[w.layer]).map((w) => (
          <Line
            key={w.id}
            points={w.points3d}
            color={LAYER_META[w.layer].color}
            lineWidth={w.criticality === 'critical' ? 3 : 2}
            dashed={w.criticality !== 'critical'}
            dashSize={0.12}
            gapSize={0.06}
          />
        ))}
    </group>
  );
};

interface Tower3DProps {
  theme: 'dark' | 'light';
}

export const Tower3D: React.FC<Tower3DProps> = ({ theme }) => {
  const [selectedId, setSelectedId] = useState<ComponentId>('psu');
  const [preset, setPreset] = useState<CameraPreset>(CAMERA_PRESETS[0]);
  const [presetVersion, setPresetVersion] = useState<number>(0);
  const [explode, setExplode] = useState<number>(0);
  const [showGlass, setShowGlass] = useState<boolean>(true);
  const [showLabels, setShowLabels] = useState<boolean>(true);
  const [showWires, setShowWires] = useState<boolean>(true);
  const [activeLayers, setActiveLayers] = useState<Record<WiringLayer, boolean>>({
    power: true,
    cooling: true,
    data: true,
    'front-panel': true,
  });

  const selectPreset = (p: CameraPreset) => {
    setPreset(p);
    setPresetVersion((v) => v + 1);
  };

  const selectedComp = COMPONENTS[selectedId];

  return (
    <div className="workspace">
      <section className="stage-panel" aria-label="3D PC Tower Internals Viewer">
        <div className="stage-toolbar">
          <div className="toolbar-group">
            {CAMERA_PRESETS.map((p) => (
              <button
                key={p.id}
                type="button"
                className={`chip ${preset.id === p.id ? 'active' : ''}`}
                onClick={() => selectPreset(p)}
              >
                <Camera size={12} />
                {p.label}
              </button>
            ))}
          </div>

          <div className="toolbar-group">
            <label className="slider-control">
              <Layers size={13} />
              Explode
              <input
                type="range"
                min={0}
                max={1}
                step={0.02}
                value={explode}
                onChange={(e) => setExplode(Number(e.target.value))}
              />
            </label>

            <button
              type="button"
              className={`chip ${showGlass ? 'active' : ''}`}
              onClick={() => setShowGlass((g) => !g)}
            >
              {showGlass ? <Eye size={12} /> : <EyeOff size={12} />}
              Glass
            </button>

            <button
              type="button"
              className={`chip ${showWires ? 'active' : ''}`}
              onClick={() => setShowWires((w) => !w)}
            >
              Cables
            </button>

            <button
              type="button"
              className={`chip ${showLabels ? 'active' : ''}`}
              onClick={() => setShowLabels((l) => !l)}
            >
              Labels
            </button>
          </div>
        </div>

        {/* Layer filter sub-bar for 3D cables */}
        <div
          className="stage-toolbar"
          style={{ padding: '7px 14px', background: 'var(--bg-panel)' }}
        >
          <div className="toolbar-group">
            <span style={{ fontSize: 11.5, color: 'var(--text-muted)', fontWeight: 600 }}>
              3D Cable Layers:
            </span>
            {(Object.keys(LAYER_META) as WiringLayer[]).map((layer) => (
              <button
                key={layer}
                type="button"
                className={`chip ${activeLayers[layer] ? 'active' : ''}`}
                onClick={() =>
                  setActiveLayers((prev) => ({ ...prev, [layer]: !prev[layer] }))
                }
              >
                <span className="dot" style={{ backgroundColor: LAYER_META[layer].color }} />
                {LAYER_META[layer].label}
              </button>
            ))}
          </div>
        </div>

        <div className="canvas-3d-wrap">
          <Canvas camera={{ position: [4.6, 2.1, 6.2], fov: 42 }} dpr={[1, 2]}>
            <color attach="background" args={[theme === 'dark' ? '#08101d' : '#f8fafc']} />
            <CameraRig preset={preset} presetVersion={presetVersion} />
            <TowerScene
              selectedId={selectedId}
              onSelect={setSelectedId}
              explode={explode}
              showGlass={showGlass}
              showLabels={showLabels}
              showWires={showWires}
              activeLayers={activeLayers}
              theme={theme}
            />
          </Canvas>
          <div className="viewport-hint">
            Left-drag: Orbit • Right-drag: Pan • Scroll: Zoom • Click any component to inspect • Tip: Try &quot;SHIFT PSU (Rear)&quot; to see side-mounted ports
          </div>
        </div>
      </section>

      {/* RIGHT INSPECTOR PANEL */}
      <aside className="inspector-panel">
        <div className="card">
          <div className="card-header">
            <div>
              <h2 className="card-title">{selectedComp.name}</h2>
              <p className="card-subtitle">{selectedComp.category}</p>
            </div>
            <span className="badge standard">{selectedComp.powerDraw}</span>
          </div>

          {selectedComp.statusNote && (
            <div className="callout warning" style={{ marginTop: 0, marginBottom: 10 }}>
              <AlertTriangle size={15} />
              <div>{selectedComp.statusNote}</div>
            </div>
          )}

          <div className="kv-list">
            <div className="kv-row">
              <span className="kv-label">Dimensions</span>
              <span className="kv-value">{selectedComp.dimensionsMm}</span>
            </div>
            {selectedComp.keySpecs.map((kv) => (
              <div key={kv.label} className="kv-row">
                <span className="kv-label">{kv.label}</span>
                <span className="kv-value">{kv.value}</span>
              </div>
            ))}
          </div>

          {selectedComp.safetyNotes.length > 0 && (
            <div className="callout danger">
              <ShieldAlert size={16} />
              <div>
                <strong>Safety &amp; Wiring:</strong>
                <ul style={{ margin: '4px 0 0', paddingLeft: 16 }}>
                  {selectedComp.safetyNotes.map((n) => (
                    <li key={n}>{n}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          <div style={{ marginTop: 12, fontSize: 12 }}>
            <a href={selectedComp.manualUrl} target="_blank" rel="noreferrer">
              {selectedComp.manualLabel}{' '}
              <ExternalLink size={12} style={{ verticalAlign: 'middle' }} />
            </a>
          </div>
        </div>

        {/* Quick Component Picker */}
        <div className="card">
          <div className="card-header" style={{ marginBottom: 8 }}>
            <div>
              <h3 className="card-title">Tower Components</h3>
              <p className="card-subtitle">Click to highlight in 3D</p>
            </div>
          </div>
          <div className="wire-list">
            {(Object.keys(COMPONENTS) as ComponentId[]).map((id) => {
              const comp = COMPONENTS[id];
              return (
                <button
                  key={id}
                  type="button"
                  className={`wire-item-btn ${selectedId === id ? 'selected' : ''}`}
                  onClick={() => setSelectedId(id)}
                >
                  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
                    <span className="dot" style={{ backgroundColor: comp.accentColor }} />
                    <span>{comp.shortName}</span>
                  </span>
                  <span
                    style={{
                      fontSize: 11,
                      color: 'var(--text-muted)',
                      fontFamily: 'var(--font-mono)',
                    }}
                  >
                    {comp.category.split(' ')[0]}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      </aside>
    </div>
  );
};
