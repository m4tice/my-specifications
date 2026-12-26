import React, { Suspense, useEffect, useMemo, useRef, useState } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import {
  ContactShadows,
  Environment,
  Html,
  Lightformer,
  Line,
  OrbitControls,
  RoundedBox,
  useGLTF,
} from '@react-three/drei';
import * as THREE from 'three';
import {
  Eye,
  EyeOff,
  Pause,
  Play,
  RotateCcw,
  Tag,
  X,
} from 'lucide-react';
import { COMPONENTS, ComponentId } from '../data/buildData';

interface PortCallout {
  id: string;
  label: string;
  detail: string;
  anchor: [number, number, number];
  elbow: [number, number, number];
  align?: 'left' | 'right';
}

interface ShowcaseConfig {
  cameraPos: [number, number, number];
  turntableY: number;
  turntableRadius: number;
  studioTheme?: 'light' | 'neutral';
  callouts: PortCallout[];
}

const SHOWCASE_CONFIGS: Record<ComponentId, ShowcaseConfig> = {
  motherboard: {
    cameraPos: [3.6, 2.2, 5.4],
    turntableY: -1.82,
    turntableRadius: 2.0,
    callouts: [
      {
        id: 'am5',
        label: 'SOCKET AM5 (LGA1718)',
        detail: 'AMD Ryzen 9000/8000/7000 • 14+2+1 80A VRM',
        anchor: [0.06, 0.62, 0.10],
        elbow: [-1.35, 1.35, 0.42],
        align: 'left',
      },
      {
        id: 'cpu-pwr',
        label: 'CPU_PWR1 + CPU_PWR2',
        detail: 'Dual 8-Pin EPS 12V CPU Power',
        anchor: [-0.88, 1.38, 0.12],
        elbow: [-1.42, 1.82, 0.30],
        align: 'left',
      },
      {
        id: 'atx-pwr',
        label: 'ATX_PWR1 (24-PIN)',
        detail: 'Primary Motherboard Power Header',
        anchor: [1.10, 0.48, 0.12],
        elbow: [1.58, 0.58, 0.35],
        align: 'right',
      },
      {
        id: 'dimm',
        label: '4× DDR5 DIMM (A2 / B2)',
        detail: 'Dual-Channel DDR5-6000+ EXPO • Up to 256GB',
        anchor: [0.68, 0.58, 0.12],
        elbow: [1.52, 1.48, 0.35],
        align: 'right',
      },
      {
        id: 'pcie1',
        label: 'PCI_E1 (PCIE 5.0 X16)',
        detail: 'Steel Armor • EZ PCIe Release • RTX 5070 Ti',
        anchor: [-0.22, -0.36, 0.10],
        elbow: [-1.42, -0.82, 0.42],
        align: 'left',
      },
      {
        id: 'm2-1',
        label: 'M2_1 SHIELD FROZR',
        detail: 'PCIe 5.0 x4 NVMe • Tool-Less Heatsink',
        anchor: [-0.28, -0.06, 0.14],
        elbow: [-1.42, -0.08, 0.45],
        align: 'left',
      },
      {
        id: 'rear-io',
        label: 'REAR I/O SHIELD',
        detail: '2× USB4 40G • 5G LAN • Wi-Fi 7 • 7.1 Optical',
        anchor: [-1.18, 0.62, 0.24],
        elbow: [-1.52, 0.66, 0.52],
        align: 'left',
      },
      {
        id: 'front-io',
        label: 'JUSBC1 + JFP1 HEADERS',
        detail: 'Front 20Gbps USB-C • USB 3.2 • Power/LED',
        anchor: [1.05, -0.82, 0.10],
        elbow: [1.56, -1.08, 0.35],
        align: 'right',
      },
    ],
  },
  gpu: {
    cameraPos: [4.2, 2.5, 4.6],
    turntableY: -0.95,
    turntableRadius: 2.1,
    callouts: [
      {
        id: '12v-2x6',
        label: '12V-2X6 (16-PIN)',
        detail: 'PCIe 5.1 Native Power • 300W TDP (Up to 600W)',
        anchor: [0.22, 0.18, 0.68],
        elbow: [0.85, 0.98, 1.05],
        align: 'right',
      },
      {
        id: 'dp',
        label: 'DISPLAYPORT 2.1B (×3)',
        detail: 'UHBR20 • Up to 8K 60Hz / 4K 480Hz DSC',
        anchor: [-1.72, 0.04, 0.16],
        elbow: [-2.28, 0.68, 0.58],
        align: 'left',
      },
      {
        id: 'hdmi',
        label: 'HDMI 2.1B (×1)',
        detail: '4K 120Hz HDR / 8K 60Hz VRR',
        anchor: [-1.72, 0.04, -0.18],
        elbow: [-2.28, -0.58, -0.52],
        align: 'left',
      },
      {
        id: 'pcie-edge',
        label: 'PCIE 5.0 X16 CONNECTOR',
        detail: 'Gold Edge Finger • Direct CPU Lanes',
        anchor: [-0.62, 0.02, -0.72],
        elbow: [-1.10, -0.72, -1.25],
        align: 'left',
      },
      {
        id: 'fans',
        label: '3× STORMFORCE FANS',
        detail: '7-Blade Claw-Textured • Zero Frozr',
        anchor: [0.15, -0.26, 0.05],
        elbow: [0.95, -0.82, 0.85],
        align: 'right',
      },
      {
        id: 'backplate',
        label: 'FLOW-THROUGH BACKPLATE',
        detail: 'Brushed Metal + Dual BIOS + MSI Dragon',
        anchor: [0.95, 0.27, -0.10],
        elbow: [1.75, 0.95, -0.55],
        align: 'right',
      },
    ],
  },
  psu: {
    cameraPos: [2.7, 1.9, 3.0],
    turntableY: -0.72,
    turntableRadius: 1.45,
    callouts: [
      {
        id: 'shift-panel',
        label: 'SHIFT SIDE TYPE-5 PANEL',
        detail: 'Micro-Fit Modular Ports Facing Right Chamber',
        anchor: [0.02, 0.02, -0.76],
        elbow: [0.65, 0.72, -1.32],
        align: 'right',
      },
      {
        id: '12v-2x6-psu',
        label: '12V-2X6 (600W RAIL)',
        detail: 'Direct 16-Pin PCIe 5.1 GPU Cable Output',
        anchor: [-0.42, 0.14, -0.76],
        elbow: [-1.18, 0.82, -1.22],
        align: 'left',
      },
      {
        id: 'atx-eps',
        label: '24-PIN ATX + EPS / PCIE',
        detail: 'Type-5 Micro-Fit Modular Connectors',
        anchor: [0.46, -0.06, -0.76],
        elbow: [1.22, -0.35, -1.28],
        align: 'right',
      },
      {
        id: 'ac-inlet',
        label: 'IEC C14 AC INLET + SWITCH',
        detail: '100–240V AC • 80 PLUS Gold • Zero RPM Mode',
        anchor: [-0.82, 0.02, 0.24],
        elbow: [-1.45, 0.65, 0.68],
        align: 'left',
      },
      {
        id: 'fan-grille',
        label: '140MM FDB INTAKE FAN',
        detail: 'Triangular Airflow Mesh • Zero RPM <40% Load',
        anchor: [0.05, 0.44, 0.05],
        elbow: [0.95, 1.05, 0.62],
        align: 'right',
      },
    ],
  },
  case: {
    cameraPos: [6.8, 3.4, 7.2],
    turntableY: -2.42,
    turntableRadius: 2.95,
    studioTheme: 'neutral',
    callouts: [
      {
        id: 'oak-slats',
        label: '10× NATURAL OAK SLATS',
        detail: 'High-Airflow Front Fascia + Dust Filter',
        anchor: [2.23, 0.15, -0.15],
        elbow: [3.25, 0.35, -0.85],
        align: 'right',
      },
      {
        id: 'top-io',
        label: 'TOP-FRONT I/O DECK',
        detail: 'Power • 3.5mm Audio/Mic • 2× USB 3.0 • USB-C',
        anchor: [1.62, 2.35, 0.0],
        elbow: [2.45, 2.95, 0.15],
        align: 'right',
      },
      {
        id: 'leather-tab',
        label: 'TAN LEATHER PULL-TAB',
        detail: 'Tool-Less Removable Top Perforated Mesh',
        anchor: [-2.24, 2.32, 0.0],
        elbow: [-2.95, 2.88, 0.25],
        align: 'left',
      },
      {
        id: 'tg-panel',
        label: 'CLEAR TEMPERED GLASS',
        detail: 'FD-C-NOR1C-04 • Chalk White Trim + Captive Screws',
        anchor: [0.35, 0.95, 1.07],
        elbow: [-1.15, 1.55, 2.05],
        align: 'left',
      },
      {
        id: 'pcie-slots',
        label: '7× VENTED PCIE SLOTS',
        detail: 'Reusable Covers • 355 mm Max GPU Clearance',
        anchor: [-2.22, -0.45, -0.25],
        elbow: [-3.25, -0.35, -0.65],
        align: 'left',
      },
      {
        id: 'psu-shroud',
        label: 'PSU SHROUD & CABLE TRAY',
        detail: '2× Rubber Grommets • 3× Fractal Velcro Straps',
        anchor: [-0.85, -1.45, 0.92],
        elbow: [-2.05, -1.75, 1.75],
        align: 'left',
      },
    ],
  },
  cpu: {
    cameraPos: [2.2, 1.8, 2.4],
    turntableY: -0.55,
    turntableRadius: 1.25,
    callouts: [
      {
        id: 'ihs',
        label: 'OCTOPUS-CUTOUT IHS',
        detail: 'Nickel-Plated Copper Heatspreader • 120W TDP',
        anchor: [0.0, 0.14, 0.0],
        elbow: [-0.92, 0.82, 0.45],
        align: 'left',
      },
      {
        id: 'vcache',
        label: '2ND-GEN 3D V-CACHE',
        detail: '8 Cores / 16 Threads • 96MB L3 Cache • Zen 5',
        anchor: [0.35, 0.12, -0.22],
        elbow: [1.18, 0.78, -0.42],
        align: 'right',
      },
      {
        id: 'lga1718',
        label: 'SOCKET AM5 (LGA1718)',
        detail: '1718 Gold Contact Pads • 28× PCIe 5.0 Lanes',
        anchor: [0.42, -0.08, 0.42],
        elbow: [1.15, -0.42, 0.92],
        align: 'right',
      },
      {
        id: 'smd',
        label: 'DECOUPLING SMD ARRAYS',
        detail: 'Top-Side Capacitors in IHS Cutouts',
        anchor: [-0.46, 0.06, 0.35],
        elbow: [-1.18, -0.28, 0.85],
        align: 'left',
      },
    ],
  },
  cooler: {
    cameraPos: [3.1, 2.1, 3.3],
    turntableY: -1.05,
    turntableRadius: 1.65,
    callouts: [
      {
        id: 'towers',
        label: 'DUAL ALUMINUM FIN TOWERS',
        detail: '154 mm Height • 16 mm Case Clearance',
        anchor: [-0.36, 0.62, 0.0],
        elbow: [-1.35, 1.25, 0.45],
        align: 'left',
      },
      {
        id: 'heatpipes',
        label: '7× 6MM AGHP HEATPIPES',
        detail: '4th-Gen Anti-Gravity Copper Pipes',
        anchor: [0.0, -0.58, 0.0],
        elbow: [-1.15, -0.82, 0.75],
        align: 'left',
      },
      {
        id: 'argb-fans',
        label: '2× TL-C12B-S V2 ARGB FANS',
        detail: '120 mm PWM (CPU_FAN1) + 5V 3-Pin ARGB',
        anchor: [0.68, 0.12, 0.15],
        elbow: [1.55, 0.72, 0.68],
        align: 'right',
      },
      {
        id: 'ram-offset',
        label: 'RAM CLEARANCE OFFSET',
        detail: 'Front Fan Shifts +8 mm for 45 mm DDR5',
        anchor: [0.68, -0.45, 0.35],
        elbow: [1.55, -0.68, 0.88],
        align: 'right',
      },
    ],
  },
  ram: {
    cameraPos: [2.4, 1.6, 2.8],
    turntableY: -0.95,
    turntableRadius: 1.35,
    callouts: [
      {
        id: 'rgb-bar',
        label: '10-ZONE RGB LIGHTBAR',
        detail: 'Individually Addressable Panoramic LEDs',
        anchor: [0.12, 0.68, 0.28],
        elbow: [1.05, 1.15, 0.65],
        align: 'right',
      },
      {
        id: 'heatsink',
        label: 'ALUMINUM HEATSPREADER',
        detail: '45 mm Tall • 32GB (2×16GB) DDR5-6000 CL30',
        anchor: [-0.14, 0.12, 0.08],
        elbow: [-1.12, 0.55, 0.65],
        align: 'left',
      },
      {
        id: 'pins-288',
        label: '288-PIN DDR5 EDGE',
        detail: 'Install in DIMMA2 + DIMMB2 (AMD EXPO)',
        anchor: [0.02, -0.65, -0.22],
        elbow: [-0.95, -0.82, -0.78],
        align: 'left',
      },
    ],
  },
  ssd: {
    cameraPos: [2.4, 1.5, 2.4],
    turntableY: -0.48,
    turntableRadius: 1.35,
    callouts: [
      {
        id: 'mkey',
        label: 'M.2 M-KEY CONNECTOR',
        detail: 'PCIe 3.0 x4 NVMe • Seated in M2_1 Slot',
        anchor: [-0.88, 0.02, 0.0],
        elbow: [-1.45, 0.58, 0.45],
        align: 'left',
      },
      {
        id: 'controller',
        label: 'SAMSUNG PHOENIX CONTROLLER',
        detail: 'Nickel-Coated Thermal Controller • 1TB V-NAND',
        anchor: [-0.28, 0.05, 0.0],
        elbow: [-0.62, 0.78, -0.45],
        align: 'left',
      },
      {
        id: 'nand',
        label: '1TB TLC V-NAND FLASH',
        detail: '3500 MB/s Read • 3300 MB/s Write • M.2 2280',
        anchor: [0.35, 0.05, 0.05],
        elbow: [1.05, 0.68, 0.55],
        align: 'right',
      },
      {
        id: 'notch',
        label: '2280 MOUNTING NOTCH',
        detail: 'Tool-Less EZ M.2 Clip II Retention',
        anchor: [0.88, 0.02, 0.0],
        elbow: [1.45, -0.35, 0.52],
        align: 'right',
      },
    ],
  },
  ssd2: {
    cameraPos: [2.4, 1.5, 2.4],
    turntableY: -0.48,
    turntableRadius: 1.35,
    callouts: [
      {
        id: 'mkey-2',
        label: 'M.2 M-KEY CONNECTOR',
        detail: 'PCIe 3.0 x4 NVMe • Seated in M2_4 Chipset Slot',
        anchor: [-0.88, 0.02, 0.0],
        elbow: [-1.45, 0.58, 0.45],
        align: 'left',
      },
      {
        id: 'nand-2',
        label: '256GB 3D NAND FLASH',
        detail: 'Secondary Scratch/OS Drive • M.2 2280',
        anchor: [0.18, 0.05, 0.02],
        elbow: [0.95, 0.72, 0.45],
        align: 'right',
      },
      {
        id: 'notch-2',
        label: '2280 MOUNTING NOTCH',
        detail: 'Under M.2 Shield Frozr 04.',
        anchor: [0.88, 0.02, 0.0],
        elbow: [1.45, -0.35, 0.52],
        align: 'right',
      },
    ],
  },
  fans: {
    cameraPos: [2.6, 1.7, 3.2],
    turntableY: -1.18,
    turntableRadius: 1.55,
    callouts: [
      {
        id: 'blades',
        label: '7× AERODYNAMIC BLADES',
        detail: 'Aspect 14 PWM • 500–1700 RPM Rifle Bearing',
        anchor: [0.0, 0.72, 0.14],
        elbow: [-1.18, 1.25, 0.58],
        align: 'left',
      },
      {
        id: 'frame-140',
        label: '140 × 140 × 25 MM FRAME',
        detail: 'Pre-Installed Dual Front Intake Pair',
        anchor: [0.68, -0.68, 0.12],
        elbow: [1.48, -0.88, 0.62],
        align: 'right',
      },
      {
        id: 'pwm-chain',
        label: '4-PIN PWM DAISY-CHAIN',
        detail: 'Connects to SYS_FAN1 Header on Motherboard',
        anchor: [0.68, 0.25, -0.05],
        elbow: [1.52, 0.62, -0.45],
        align: 'right',
      },
    ],
  },
};

/* -------------------------------------------------------------------------- */
/* Standalone Showcase 3D Models                                              */
/* -------------------------------------------------------------------------- */
const GltfAsset: React.FC<{ url: string }> = ({ url }) => {
  const { scene } = useGLTF(url);
  const cloned = useMemo(() => scene.clone(true), [scene]);
  return <primitive object={cloned} />;
};

const ShowcaseFanUnit: React.FC<{ position?: [number, number, number]; radius?: number; rgb?: boolean }> = ({
  position = [0, 0, 0],
  radius = 0.64,
  rgb = false,
}) => {
  const bladesRef = useRef<THREE.Group>(null);
  useFrame((_, delta) => {
    if (bladesRef.current) bladesRef.current.rotation.z -= delta * 2.2;
  });
  return (
    <group position={position}>
      {/* Outer 140mm / 120mm square frame */}
      <RoundedBox args={[radius * 2.15, radius * 2.15, 0.22]} radius={0.05}>
        <meshStandardMaterial color="#1e293b" roughness={0.45} metalness={0.2} />
      </RoundedBox>
      <mesh>
        <torusGeometry args={[radius * 0.92, 0.065, 16, 40]} />
        <meshStandardMaterial
          color={rgb ? '#06b6d4' : '#334155'}
          emissive={rgb ? '#06b6d4' : '#000000'}
          emissiveIntensity={rgb ? 0.5 : 0}
          roughness={0.35}
          metalness={0.3}
        />
      </mesh>
      <group ref={bladesRef}>
        <mesh rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[radius * 0.26, radius * 0.26, 0.16, 24]} />
          <meshStandardMaterial color="#0f172a" roughness={0.35} metalness={0.4} />
        </mesh>
        {[0, 1, 2, 3, 4, 5, 6].map((i) => {
          const a = (i * Math.PI * 2) / 7;
          return (
            <mesh
              key={i}
              rotation={[0.25, 0, a]}
              position={[Math.cos(a) * radius * 0.54, Math.sin(a) * radius * 0.54, 0]}
            >
              <boxGeometry args={[radius * 0.58, 0.14, 0.03]} />
              <meshStandardMaterial
                color={rgb ? '#67e8f9' : '#475569'}
                roughness={0.35}
                metalness={0.15}
              />
            </mesh>
          );
        })}
      </group>
    </group>
  );
};

const ShowcaseModel: React.FC<{ componentId: ComponentId; showCasePanels: boolean }> = ({
  componentId,
  showCasePanels,
}) => {
  switch (componentId) {
    case 'motherboard':
      return <GltfAsset url="./models/motherboard.glb" />;
    case 'gpu':
      return <GltfAsset url="./models/gpu.glb" />;
    case 'psu':
      return <GltfAsset url="./models/psu.glb" />;
    case 'case':
      return (
        <group>
          <GltfAsset url="./models/case.glb" />
          {showCasePanels && <GltfAsset url="./models/case_glass.glb" />}
          {showCasePanels && <GltfAsset url="./models/case_right.glb" />}
        </group>
      );
    case 'cpu':
      return (
        <group>
          {/* Green AM5 substrate PCB */}
          <RoundedBox args={[1.15, 0.08, 1.15]} radius={0.02} position={[0, -0.02, 0]}>
            <meshStandardMaterial color="#15803d" roughness={0.45} metalness={0.25} />
          </RoundedBox>
          {/* Gold bottom pad plate */}
          <mesh position={[0, -0.068, 0]}>
            <boxGeometry args={[1.08, 0.015, 1.08]} />
            <meshStandardMaterial color="#eab308" roughness={0.28} metalness={0.88} />
          </mesh>
          {/* AM5 Octopus-cutout Nickel IHS */}
          <RoundedBox args={[0.92, 0.14, 0.92]} radius={0.03} position={[0, 0.08, 0]}>
            <meshStandardMaterial color="#cbd5e1" roughness={0.22} metalness={0.82} />
          </RoundedBox>
          {/* SMD capacitor clusters along perimeter */}
          {[-0.46, 0.46].map((x) =>
            [-0.25, 0.25].map((z) => (
              <mesh key={`${x}-${z}`} position={[x, 0.04, z]}>
                <boxGeometry args={[0.07, 0.04, 0.16]} />
                <meshStandardMaterial color="#92400e" roughness={0.5} metalness={0.4} />
              </mesh>
            ))
          )}
        </group>
      );
    case 'cooler':
      return (
        <group>
          {/* Copper Coldplate & 7x Heatpipes */}
          <RoundedBox args={[0.48, 0.10, 0.48]} radius={0.02} position={[0, -0.62, 0]}>
            <meshStandardMaterial color="#b45309" roughness={0.25} metalness={0.88} />
          </RoundedBox>
          {[-0.24, -0.16, -0.08, 0, 0.08, 0.16, 0.24].map((zOff, i) => (
            <mesh key={i} position={[0, -0.35, zOff]} rotation={[0, 0, Math.PI / 2]}>
              <cylinderGeometry args={[0.028, 0.028, 0.78, 12]} />
              <meshStandardMaterial color="#d97706" roughness={0.28} metalness={0.85} />
            </mesh>
          ))}
          {/* Dual Fin Towers */}
          <RoundedBox args={[0.44, 1.32, 1.26]} radius={0.03} position={[-0.36, 0.08, 0]}>
            <meshStandardMaterial color="#94a3b8" roughness={0.28} metalness={0.78} />
          </RoundedBox>
          <RoundedBox args={[0.44, 1.32, 1.26]} radius={0.03} position={[0.36, 0.08, 0]}>
            <meshStandardMaterial color="#94a3b8" roughness={0.28} metalness={0.78} />
          </RoundedBox>
          {/* Middle & Front ARGB 120mm Fans */}
          <group position={[0, 0.08, 0]} rotation={[0, Math.PI / 2, 0]}>
            <ShowcaseFanUnit radius={0.54} rgb />
          </group>
          <group position={[0.69, 0.16, 0]} rotation={[0, Math.PI / 2, 0]}>
            <ShowcaseFanUnit radius={0.54} rgb />
          </group>
        </group>
      );
    case 'ram':
      return (
        <group>
          {[-0.16, 0.16].map((xOff, idx) => (
            <group key={idx} position={[xOff, 0, 0]}>
              <RoundedBox args={[0.10, 1.42, 0.44]} radius={0.015}>
                <meshStandardMaterial color="#1e293b" roughness={0.32} metalness={0.58} />
              </RoundedBox>
              {/* Gold 288-pin edge */}
              <mesh position={[0, -0.73, 0]}>
                <boxGeometry args={[0.04, 0.08, 0.40]} />
                <meshStandardMaterial color="#eab308" roughness={0.25} metalness={0.9} />
              </mesh>
              {/* Panoramic RGB Lightbar */}
              <mesh position={[0, 0.72, 0]}>
                <boxGeometry args={[0.09, 0.08, 0.42]} />
                <meshStandardMaterial
                  color="#38bdf8"
                  emissive="#38bdf8"
                  emissiveIntensity={0.85}
                  roughness={0.2}
                />
              </mesh>
            </group>
          ))}
        </group>
      );
    case 'ssd':
    case 'ssd2': {
      const accent = componentId === 'ssd' ? '#7c3aed' : '#4338ca';
      return (
        <group>
          {/* M.2 2280 PCB */}
          <RoundedBox args={[1.82, 0.04, 0.50]} radius={0.01}>
            <meshStandardMaterial color="#0f172a" roughness={0.42} metalness={0.35} />
          </RoundedBox>
          {/* Gold M-Key Connector */}
          <mesh position={[-0.92, 0, 0]}>
            <boxGeometry args={[0.12, 0.042, 0.44]} />
            <meshStandardMaterial color="#eab308" roughness={0.25} metalness={0.9} />
          </mesh>
          {/* Controller IC */}
          <RoundedBox args={[0.32, 0.05, 0.32]} radius={0.01} position={[-0.36, 0.04, 0]}>
            <meshStandardMaterial color="#94a3b8" roughness={0.28} metalness={0.78} />
          </RoundedBox>
          {/* NAND Packages */}
          {[0.15, 0.56].map((x) => (
            <RoundedBox key={x} args={[0.34, 0.045, 0.36]} radius={0.01} position={[x, 0.038, 0]}>
              <meshStandardMaterial color="#1e293b" roughness={0.38} metalness={0.3} />
            </RoundedBox>
          ))}
          {/* Label accent stripe */}
          <mesh position={[0.10, 0.065, 0]}>
            <boxGeometry args={[1.15, 0.004, 0.34]} />
            <meshStandardMaterial color={accent} roughness={0.45} />
          </mesh>
        </group>
      );
    }
    case 'fans':
      return (
        <group>
          <ShowcaseFanUnit position={[0, 0.76, 0]} radius={0.64} />
          <ShowcaseFanUnit position={[0, -0.76, 0]} radius={0.64} />
        </group>
      );
  }
};

/* -------------------------------------------------------------------------- */
/* Technical Illustration Leader-Line Callout                                 */
/* -------------------------------------------------------------------------- */
interface TechnicalCalloutProps {
  callout: PortCallout;
  active: boolean;
  dimmed: boolean;
  onSelect: () => void;
}

const TechnicalCallout: React.FC<TechnicalCalloutProps> = ({
  callout,
  active,
  dimmed,
  onSelect,
}) => {
  const pulseRef = useRef<THREE.Mesh>(null);
  const ink = active ? '#0284c7' : '#0f172a';

  useFrame(({ clock }) => {
    if (active && pulseRef.current) {
      const s = 1 + 0.35 * Math.sin(clock.getElapsedTime() * 5);
      pulseRef.current.scale.setScalar(s);
    }
  });

  return (
    <group>
      {/* Solid anchor dot pinned onto the 3D port */}
      <mesh position={callout.anchor}>
        <sphereGeometry args={[active ? 0.055 : 0.036, 16, 16]} />
        <meshBasicMaterial color={active ? '#0284c7' : '#0f172a'} />
      </mesh>

      {/* High-contrast pulsing halo ring when selected */}
      {active && (
        <mesh ref={pulseRef} position={callout.anchor}>
          <sphereGeometry args={[0.095, 16, 16]} />
          <meshBasicMaterial color="#38bdf8" transparent opacity={0.45} depthWrite={false} />
        </mesh>
      )}

      {/* Crisp angled leader line */}
      <Line
        points={[callout.anchor, callout.elbow]}
        color={ink}
        lineWidth={active ? 3.2 : 1.4}
        transparent={dimmed}
        opacity={dimmed ? 0.35 : 1}
      />

      {/* Clean horizontal underline shelf + uppercase technical label */}
      <Html
        position={callout.elbow}
        center={false}
        zIndexRange={active ? [200, 150] : [100, 0]}
        style={{ pointerEvents: 'auto' }}
      >
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onSelect();
          }}
          className={`tech-callout ${callout.align === 'left' ? 'align-left' : 'align-right'} ${
            active ? 'active' : ''
          } ${dimmed ? 'dimmed' : ''}`}
        >
          <span className="tech-callout-title">{callout.label}</span>
          <span className="tech-callout-detail">{callout.detail}</span>
        </button>
      </Html>
    </group>
  );
};

/* -------------------------------------------------------------------------- */
/* Rotating Showroom Stage                                                    */
/* -------------------------------------------------------------------------- */
interface ShowroomStageProps {
  componentId: ComponentId;
  config: ShowcaseConfig;
  spinning: boolean;
  showCallouts: boolean;
  showCasePanels: boolean;
  activeCalloutId: string | null;
  onSelectCallout: (id: string) => void;
  resetCounter: number;
}

const ShowroomStage: React.FC<ShowroomStageProps> = ({
  componentId,
  config,
  spinning,
  showCallouts,
  showCasePanels,
  activeCalloutId,
  onSelectCallout,
  resetCounter,
}) => {
  const turntableRef = useRef<THREE.Group>(null);
  const controlsRef = useRef<any>(null);
  const userDragging = useRef(false);
  const { camera, gl } = useThree();
  const isNeutral = config.studioTheme === 'neutral';

  useEffect(() => {
    gl.toneMappingExposure = isNeutral ? 1.0 : 1.35;
  }, [gl, isNeutral]);

  useEffect(() => {
    camera.position.set(...config.cameraPos);
    if (controlsRef.current) {
      controlsRef.current.target.set(0, 0, 0);
      controlsRef.current.update();
    }
    if (turntableRef.current) {
      turntableRef.current.rotation.y = 0;
    }
  }, [camera, config, resetCounter]);

  useFrame((_, delta) => {
    // Slow clockwise showroom turntable spin (looking from +Y downward -> negative Y rotation)
    if (spinning && !userDragging.current && turntableRef.current) {
      turntableRef.current.rotation.y -= delta * 0.28;
    }
  });

  return (
    <>
      <color attach="background" args={[isNeutral ? '#e2e8f0' : '#f8fafc']} />

      {/* Balanced 360-degree studio lighting: neutral contrast for Chalk White chassis, high-key softbox for dark PCBs */}
      <hemisphereLight args={['#ffffff', isNeutral ? '#94a3b8' : '#cbd5e1', isNeutral ? 0.95 : 1.65]} />
      <ambientLight intensity={isNeutral ? 0.45 : 1.25} />
      <directionalLight position={[5, 8, 7]} intensity={isNeutral ? 1.45 : 2.2} color="#ffffff" />
      <directionalLight position={[-6, 3, 6]} intensity={isNeutral ? 0.65 : 1.55} color="#f1f5f9" />
      <directionalLight position={[0, 5, -7]} intensity={isNeutral ? 0.85 : 1.45} color="#e2e8f0" />
      <directionalLight position={[0, -4, 5]} intensity={isNeutral ? 0.35 : 0.75} color="#cbd5e1" />
      <Environment resolution={256} environmentIntensity={isNeutral ? 0.85 : 1.6}>
        <Lightformer form="rect" intensity={3.2} position={[0, 7, 2]} rotation={[Math.PI / 2, 0, 0]} scale={[12, 12, 1]} color="#ffffff" />
        <Lightformer form="rect" intensity={2.8} position={[5, 3, 7]} scale={[9, 7, 1]} color="#ffffff" />
        <Lightformer form="rect" intensity={2.6} position={[-6, 2, 6]} scale={[9, 7, 1]} color="#f8fafc" />
        <Lightformer form="rect" intensity={2.2} position={[0, 2, -8]} scale={[10, 7, 1]} color="#f1f5f9" />
        <Lightformer form="ring" intensity={1.8} position={[0, -5, 0]} rotation={[-Math.PI / 2, 0, 0]} scale={[10, 10, 1]} color="#e2e8f0" />
      </Environment>

      {/* Barely-noticeable soft studio floor shadow cast by the spinning model */}
      <ContactShadows
        position={[0, config.turntableY, 0]}
        opacity={isNeutral ? 0.26 : 0.18}
        scale={config.turntableRadius * 3.4}
        blur={2.8}
        far={Math.max(4, config.turntableRadius * 2.5)}
        resolution={256}
        color="#334155"
      />

      {/* Clockwise-spinning showcase assembly (model + anchored technical callouts) */}
      <group ref={turntableRef}>
        <Suspense fallback={null}>
          <ShowcaseModel componentId={componentId} showCasePanels={showCasePanels} />
        </Suspense>

        {showCallouts &&
          config.callouts.map((c) => (
            <TechnicalCallout
              key={c.id}
              callout={c}
              active={activeCalloutId === c.id}
              dimmed={activeCalloutId !== null && activeCalloutId !== c.id}
              onSelect={() => onSelectCallout(c.id)}
            />
          ))}
      </group>

      <OrbitControls
        ref={controlsRef}
        enableDamping
        dampingFactor={0.08}
        minDistance={1.5}
        maxDistance={16}
        onStart={() => {
          userDragging.current = true;
        }}
        onEnd={() => {
          userDragging.current = false;
        }}
      />
    </>
  );
};

/* -------------------------------------------------------------------------- */
/* Modal Sub-Window                                                           */
/* -------------------------------------------------------------------------- */
interface ComponentShowcaseModalProps {
  componentId: ComponentId | null;
  onClose: () => void;
}

export const ComponentShowcaseModal: React.FC<ComponentShowcaseModalProps> = ({
  componentId,
  onClose,
}) => {
  const [spinning, setSpinning] = useState(true);
  const [showCallouts, setShowCallouts] = useState(true);
  const [showCasePanels, setShowCasePanels] = useState(true);
  const [activeCalloutId, setActiveCalloutId] = useState<string | null>(null);
  const [resetCounter, setResetCounter] = useState(0);

  useEffect(() => {
    setSpinning(true);
    setShowCallouts(true);
    setShowCasePanels(true);
    setActiveCalloutId(null);
    setResetCounter((c) => c + 1);
  }, [componentId]);

  useEffect(() => {
    if (!componentId) return;
    const onKeyDown = (ev: KeyboardEvent) => {
      if (ev.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [componentId, onClose]);

  if (!componentId) return null;

  const comp = COMPONENTS[componentId];
  const config = SHOWCASE_CONFIGS[componentId];
  const activeCallout = config.callouts.find((c) => c.id === activeCalloutId) ?? null;

  return (
    <div
      className="showcase-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label={`${comp.name} 3D Detail Showcase`}
      onClick={onClose}
    >
      <div className="showcase-window" onClick={(e) => e.stopPropagation()}>
        {/* Header Bar */}
        <header className="showcase-header">
          <div className="showcase-title-group">
            <span className="dot" style={{ backgroundColor: comp.accentColor }} />
            <div>
              <h2 className="showcase-title">{comp.name}</h2>
              <p className="showcase-subtitle">
                {comp.category} • {comp.dimensionsMm} • {comp.powerDraw}
              </p>
            </div>
          </div>

          <div className="showcase-actions">
            {componentId === 'case' && (
              <button
                type="button"
                className={`showcase-btn ${showCasePanels ? 'active' : ''}`}
                onClick={() => setShowCasePanels((v) => !v)}
              >
                {showCasePanels ? <Eye size={13} /> : <EyeOff size={13} />}
                Side Panels
              </button>
            )}

            <button
              type="button"
              className={`showcase-btn ${spinning ? 'active' : ''}`}
              onClick={() => setSpinning((s) => !s)}
            >
              {spinning ? <Pause size={13} /> : <Play size={13} />}
              {spinning ? 'Spinning CW' : 'Paused'}
            </button>

            <button
              type="button"
              className={`showcase-btn ${showCallouts ? 'active' : ''}`}
              onClick={() => setShowCallouts((c) => !c)}
            >
              <Tag size={13} />
              Port Labels
            </button>

            <button
              type="button"
              className="showcase-btn"
              onClick={() => setResetCounter((c) => c + 1)}
            >
              <RotateCcw size={13} />
              Reset
            </button>

            <button
              type="button"
              className="showcase-close-btn"
              onClick={onClose}
              aria-label="Close detail showcase"
            >
              <X size={16} />
            </button>
          </div>
        </header>

        {/* Technical Showroom 3D Stage */}
        <div className="showcase-stage">
          <Canvas
            camera={{ position: config.cameraPos, fov: 36 }}
            dpr={[1, 2]}
            gl={{
              antialias: true,
              toneMapping: THREE.ACESFilmicToneMapping,
              toneMappingExposure: 1.35,
            }}
          >
            <ShowroomStage
              componentId={componentId}
              config={config}
              spinning={spinning}
              showCallouts={showCallouts}
              showCasePanels={showCasePanels}
              activeCalloutId={activeCalloutId}
              onSelectCallout={(id) =>
                setActiveCalloutId((prev) => (prev === id ? null : id))
              }
              resetCounter={resetCounter}
            />
          </Canvas>

          <div className={`showcase-hint ${activeCallout ? 'active' : ''}`}>
            {activeCallout ? (
              <>
                <strong>{activeCallout.label}:</strong> {activeCallout.detail}
              </>
            ) : (
              'Showroom Mode: Slow Clockwise Spin • Drag to Orbit • Scroll to Zoom • Click any port label to highlight'
            )}
          </div>
        </div>

        {/* Bottom Port & Specification Strip */}
        <footer className="showcase-footer">
          <div className="showcase-port-chips">
            {config.callouts.map((c) => (
              <button
                key={c.id}
                type="button"
                className={`showcase-port-chip ${activeCalloutId === c.id ? 'active' : ''}`}
                onClick={() =>
                  setActiveCalloutId((prev) => (prev === c.id ? null : c.id))
                }
              >
                <span className="showcase-port-name">{c.label}</span>
                <span className="showcase-port-spec">{c.detail}</span>
              </button>
            ))}
          </div>
        </footer>
      </div>
    </div>
  );
};
