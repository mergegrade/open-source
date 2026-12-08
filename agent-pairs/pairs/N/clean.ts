import { pointFrom, pointRotateRads } from "@excalidraw/math";
import { DRAGGING_THRESHOLD } from "@excalidraw/common";
import {
  getBoundTextElement,
  getElementsInGroup,
  getFrameChildren,
  getSelectedGroupIds,
  isBindingElement,
  isFrameLikeElement,
  isInGroup,
  unbindBindingElement,
  updateBindings,
} from "@excalidraw/element";

import type { GlobalPoint, Radians } from "@excalidraw/math";
import type {
  ElementsMap,
  ExcalidrawElement,
  NonDeletedExcalidrawElement,
} from "@excalidraw/element/types";
import type { Scene } from "@excalidraw/element";

import type { AppState } from "../../types";

export type StatsInputProperty =
  | "x"
  | "y"
  | "width"
  | "height"
  | "angle"
  | "fontSize"
  | "gridStep";

export const SMALLEST_DELTA = 0.01;
export const STEP_SIZE = 10;

export const isPropertyEditable = (
  element: ExcalidrawElement,
  property: keyof ExcalidrawElement,
) => {
  const isFrameAngle = property === "angle" && isFrameLikeElement(element);
  return !isFrameAngle;
};

export const getStepSizedValue = (value: number, stepSize: number) => {
  const shiftedValue = value + stepSize / 2;
  return shiftedValue - (shiftedValue % stepSize);
};

export type AtomicUnit = Record<string, true>;
export const getElementsInAtomicUnit = (
  atomicUnit: AtomicUnit,
  elementsMap: ElementsMap,
  originalElementsMap?: ElementsMap,
) => {
  const sourceMap = originalElementsMap ?? elementsMap;
  const pairs = Object.keys(atomicUnit).map((id) => ({
    original: sourceMap.get(id),
    latest: elementsMap.get(id),
  }));

  return pairs.filter(
    ({ original, latest }) => original !== undefined && latest !== undefined,
  ) as {
    original: NonDeletedExcalidrawElement;
    latest: NonDeletedExcalidrawElement;
  }[];
};

export const newOrigin = (
  x1: number,
  y1: number,
  w1: number,
  h1: number,
  w2: number,
  h2: number,
  angle: number,
) => {
  /**
   * The formula below is the result of solving
   *   rotate(x1, y1, cx1, cy1, angle) = rotate(x2, y2, cx2, cy2, angle)
   * where rotate is the function defined in math.ts
   *
   * This is so that the new origin (x2, y2),
   * when rotated against the new center (cx2, cy2),
   * coincides with (x1, y1) rotated against (cx1, cy1)
   *
   * The reason for doing this computation is so the element's top left corner
   * on the canvas remains fixed after any changes in its dimension.
   */

  const cos = Math.cos(angle);
  const sin = Math.sin(angle);

  return {
    x: x1 + (w1 - w2) / 2 + ((w2 - w1) / 2) * cos + ((h1 - h2) / 2) * sin,
    y: y1 + (h1 - h2) / 2 + ((w2 - w1) / 2) * sin + ((h2 - h1) / 2) * cos,
  };
};

const getCenter = ({ x, y, width, height }: ExcalidrawElement) =>
  pointFrom<GlobalPoint>(x + width / 2, y + height / 2);

const getRotatedTopLeft = (element: ExcalidrawElement) =>
  pointRotateRads(
    pointFrom<GlobalPoint>(element.x, element.y),
    getCenter(element),
    element.angle,
  );

type Movement = {
  changeInX: number;
  changeInY: number;
  scene: Scene;
  appState: AppState;
  originalElementsMap: ElementsMap;
  informMutation: boolean;
};

const getUnrotatedOrigin = (
  element: ExcalidrawElement,
  rotatedTopLeft: GlobalPoint,
  { changeInX, changeInY }: Movement,
) => {
  const [cx, cy] = getCenter(element);
  const [x, y] = pointRotateRads(
    rotatedTopLeft,
    pointFrom<GlobalPoint>(cx + changeInX, cy + changeInY),
    -element.angle as Radians,
  );
  return { x, y };
};

const setPosition = (
  element: ExcalidrawElement,
  position: { x: number; y: number },
  { scene, informMutation }: Movement,
) => {
  scene.mutateElement(element, position, {
    informMutation,
    isDragging: false,
  });
};

const moveBoundText = (container: ExcalidrawElement, movement: Movement) => {
  const { changeInX, changeInY, scene, originalElementsMap } = movement;
  const text = getBoundTextElement(container, originalElementsMap);
  if (!text) {
    return;
  }

  const latestText = scene.getNonDeletedElementsMap().get(text.id);
  if (!latestText) {
    return;
  }

  const position = { x: text.x + changeInX, y: text.y + changeInY };
  setPosition(latestText, position, movement);
};

const moveFrameChildren = (frameId: string, movement: Movement) => {
  const { changeInX, changeInY, scene, appState } = movement;
  const elementsMap = scene.getNonDeletedElementsMap();
  const children = getFrameChildren(movement.originalElementsMap, frameId);

  children.forEach((child) => {
    const latestChild = elementsMap.get(child.id);
    if (!latestChild) {
      return;
    }

    const [topLeftX, topLeftY] = getRotatedTopLeft(child);
    const newTopLeft = pointFrom<GlobalPoint>(
      Math.round(topLeftX + changeInX),
      Math.round(topLeftY + changeInY),
    );
    const position = getUnrotatedOrigin(child, newTopLeft, movement);

    setPosition(latestChild, position, movement);
    updateBindings(latestChild, scene, appState, {
      simultaneouslyUpdated: children,
    });
  });
};

// returns false if the move is too small to detach a bound arrow
const unbindForMove = (
  element: ExcalidrawElement,
  newX: number,
  newY: number,
  scene: Scene,
) => {
  const isBound =
    isBindingElement(element) && (element.startBinding || element.endBinding);
  if (!isBound) {
    return true;
  }

  const isBelowThreshold =
    Math.abs(newX - element.x) < DRAGGING_THRESHOLD &&
    Math.abs(newY - element.y) < DRAGGING_THRESHOLD;
  if (isBelowThreshold) {
    return false;
  }

  unbindBindingElement(element, "start", scene);
  unbindBindingElement(element, "end", scene);
  return true;
};

export const moveElement = (
  newTopLeftX: number,
  newTopLeftY: number,
  originalElement: ExcalidrawElement,
  scene: Scene,
  appState: AppState,
  originalElementsMap: ElementsMap,
  shouldInformMutation = true,
) => {
  if (!unbindForMove(originalElement, newTopLeftX, newTopLeftY, scene)) {
    return;
  }

  const elementsMap = scene.getNonDeletedElementsMap();
  const latestElement = elementsMap.get(originalElement.id);
  if (!latestElement) {
    return;
  }

  const [topLeftX, topLeftY] = getRotatedTopLeft(originalElement);
  const movement: Movement = {
    changeInX: newTopLeftX - topLeftX,
    changeInY: newTopLeftY - topLeftY,
    scene,
    appState,
    originalElementsMap,
    informMutation: shouldInformMutation,
  };
  const newTopLeft = pointFrom<GlobalPoint>(newTopLeftX, newTopLeftY);
  const position = getUnrotatedOrigin(originalElement, newTopLeft, movement);

  setPosition(latestElement, position, movement);
  updateBindings(latestElement, scene, appState);
  moveBoundText(originalElement, movement);

  if (isFrameLikeElement(originalElement)) {
    moveFrameChildren(originalElement.id, movement);
  }
};

const toAtomicUnit = (elements: readonly ExcalidrawElement[]) =>
  elements.reduce((unit, element) => {
    unit[element.id] = true;
    return unit;
  }, {} as AtomicUnit);

export const getAtomicUnits = (
  targetElements: readonly ExcalidrawElement[],
  appState: AppState,
) => {
  const groupUnits = getSelectedGroupIds(appState).map((groupId) =>
    toAtomicUnit(getElementsInGroup(targetElements, groupId)),
  );
  const ungroupedUnits = targetElements
    .filter((element) => !isInGroup(element))
    .map((element) => toAtomicUnit([element]));

  return [...groupUnits, ...ungroupedUnits];
};
