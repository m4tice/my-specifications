import React, { useEffect, useMemo, useState } from 'react';
import { Line, useGLTF } from '@react-three/drei';
import * as THREE from 'three';
import {
  ComponentId,
  LAYER_META,
  WIRING_CONNECTIONS,
  WiringConnection,
  WiringLayer,
} from '../data/buildData';

const HARNESS_URL = './models/cables_harness.glb?v=4';

const DIRECT_SLOT_IDS = new Set(['wire-pcie-gpu', 'wire-m2-ssd', 'wire-m2-ssd2']);

interface HarnessCableProps {
  wire: WiringConnection;
  sourceObj: THREE.Object3D;
  isSelectedWire: boolean;
  isLinkedToComponent: boolean;
  hasAnyWireSelected: boolean;
  onSelectWire: (wireId: string) => void;
}

const HarnessCable: React.FC<HarnessCableProps> = ({
  wire,
  sourceObj,
  isSelectedWire,
  isLinkedToComponent,
  hasAnyWireSelected,
  onSelectWire,
}) => {
  const [hovered, setHovered] = useState(false);
  const layerColor = LAYER_META[wire.layer].color;

  // Clone object + its sleeve material so each cable can highlight independently
  const { cloned, sleeveMats } = useMemo(() => {
    const clone = sourceObj.clone(true);
    const sleeves: THREE.MeshStandardMaterial[] = [];

    clone.traverse((child) => {
      if ((child as THREE.Mesh).isMesh) {
        const mesh = child as THREE.Mesh;
        const origMats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
        const clonedMats = origMats.map((m) => {
          const cm = m.clone() as THREE.MeshStandardMaterial;
          if (cm.name && cm.name.startsWith('Cable_Braided')) {
            sleeves.push(cm);
          }
          return cm;
        });
        mesh.material = Array.isArray(mesh.material) ? clonedMats : clonedMats[0];
      }
    });

    return { cloned: clone, sleeveMats: sleeves };
  }, [sourceObj]);

  useEffect(() => {
    const baseSleeve = new THREE.Color('#232933');
    const accent = new THREE.Color(layerColor);
    const dim = hasAnyWireSelected && !isSelectedWire && !hovered;

    for (const mat of sleeveMats) {
      if (isSelectedWire || hovered) {
        mat.color.copy(accent);
        mat.emissive.copy(accent);
        mat.emissiveIntensity = isSelectedWire ? 0.55 : 0.38;
      } else if (isLinkedToComponent && !hasAnyWireSelected) {
        mat.color.copy(baseSleeve).lerp(accent, 0.55);
        mat.emissive.copy(accent);
        mat.emissiveIntensity = 0.22;
      } else {
        mat.color.copy(baseSleeve);
        mat.emissive.copy(accent);
        mat.emissiveIntensity = dim ? 0.01 : 0.05;
      }
      mat.opacity = dim ? 0.35 : 1.0;
      mat.transparent = dim;
      mat.needsUpdate = true;
    }
  }, [sleeveMats, layerColor, isSelectedWire, isLinkedToComponent, hasAnyWireSelected, hovered]);

  useEffect(() => {
    return () => {
      cloned.traverse((child) => {
        if ((child as THREE.Mesh).isMesh) {
          const mesh = child as THREE.Mesh;
          const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
          mats.forEach((m) => m.dispose());
        }
      });
    };
  }, [cloned]);

  return (
    <primitive
      object={cloned}
      onClick={(ev: any) => {
        ev.stopPropagation();
        onSelectWire(wire.id);
      }}
      onPointerOver={(ev: any) => {
        ev.stopPropagation();
        setHovered(true);
        document.body.style.cursor = 'pointer';
      }}
      onPointerOut={() => {
        setHovered(false);
        document.body.style.cursor = 'auto';
      }}
    />
  );
};

export interface CableHarness3DProps {
  activeLayers: Record<WiringLayer, boolean>;
  selectedId: ComponentId;
  selectedWireId: string | null;
  onSelectWire: (wireId: string) => void;
}

export const CableHarness3D: React.FC<CableHarness3DProps> = ({
  activeLayers,
  selectedId,
  selectedWireId,
  onSelectWire,
}) => {
  const { scene } = useGLTF(HARNESS_URL);

  const cableObjects = useMemo(() => {
    const map: Record<string, THREE.Object3D> = {};
    scene.traverse((obj) => {
      if (obj.name.startsWith('Cable_wire-')) {
        const wireId = obj.name.slice('Cable_'.length);
        map[wireId] = obj;
      }
    });
    return map;
  }, [scene]);

  const visibleWires = useMemo(
    () => WIRING_CONNECTIONS.filter((w) => activeLayers[w.layer]),
    [activeLayers]
  );

  return (
    <group name="CableHarness3D">
      {visibleWires.map((wire) => {
        if (DIRECT_SLOT_IDS.has(wire.id)) {
          return (
            <Line
              key={wire.id}
              points={wire.points3d}
              color={LAYER_META[wire.layer].color}
              lineWidth={selectedWireId === wire.id ? 3.5 : 2}
              dashed
              dashSize={0.12}
              gapSize={0.07}
            />
          );
        }

        const obj = cableObjects[wire.id];
        if (!obj) return null;

        const isLinked =
          wire.from.componentId === selectedId || wire.to.componentId === selectedId;

        return (
          <HarnessCable
            key={wire.id}
            wire={wire}
            sourceObj={obj}
            isSelectedWire={selectedWireId === wire.id}
            isLinkedToComponent={isLinked}
            hasAnyWireSelected={selectedWireId !== null}
            onSelectWire={onSelectWire}
          />
        );
      })}
    </group>
  );
};

useGLTF.preload(HARNESS_URL);
