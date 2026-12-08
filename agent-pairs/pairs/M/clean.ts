import {
  COLOR_CHARCOAL_BLACK,
  COLOR_VOICE_CALL,
  COLOR_WHITE,
  THEME,
  UserIdleState,
} from "@excalidraw/common";

import { roundRect } from "./renderer/roundRect";

import type { InteractiveCanvasRenderConfig } from "./scene/types";
import type {
  Collaborator,
  InteractiveCanvasAppState,
  SocketId,
} from "./types";

const CURSOR_WIDTH = 11;
const CURSOR_HEIGHT = 14;
const CURSOR_POINTS = [
  [0, 0],
  [0, 14],
  [4, 9],
  [11, 8],
];
const INACTIVE_CURSOR_POINTS = [
  [-1, -1],
  [-1, 15],
  [5, 10],
  [12, 9],
];
const INACTIVE_CURSOR_ALPHA = 0.3;
const CLICK_RING_RADIUS = 15;
const CLICK_RING_OUTER_COLOR = "#ffffff88";
const SPEAKING_COLOR_DARK_THEME = "#2f6330";
const SPEAKING_BAR_HEIGHTS = [8, 16, 8];
const USERNAME_FONT = "600 12px sans-serif";
const USERNAME_PADDING_X = 5;
const USERNAME_PADDING_Y = 3;
const USERNAME_BOX_RADIUS = 8;

type Cursor = { context: CanvasRenderingContext2D; x: number; y: number };
type Box = { x: number; y: number; width: number; height: number };

function hashToInteger(id: string) {
  let hash = 0;
  for (let i = 0; i < id.length; i++) {
    const charCode = id.charCodeAt(i);
    hash = (hash << 5) - hash + charCode;
  }
  return hash;
}

export const getClientColor = (
  socketId: SocketId,
  collaborator: Collaborator | undefined,
) => {
  // to get more even distribution in case `id` is not uniformly distributed to
  // begin with, we hash it
  const hash = Math.abs(hashToInteger(collaborator?.id || socketId));
  // we want to get a multiple of 10 number in the range of 0-360 (in other
  // words a hue value of step size 10). There are 37 such values including 0.
  const hue = (hash % 37) * 10;
  return `hsl(${hue}, 100%, 83%)`;
};

/**
 * returns first char, capitalized
 */
export const getNameInitial = (name?: string | null) => {
  // first char can be a surrogate pair, hence using codePointAt
  const firstCodePoint = name?.trim()?.codePointAt(0);
  return (
    firstCodePoint ? String.fromCodePoint(firstCodePoint) : "?"
  ).toUpperCase();
};

const clampToRange = (value: number, max: number) =>
  Math.min(Math.max(value, 0), max);

const setPaintColor = (context: CanvasRenderingContext2D, color: string) => {
  context.fillStyle = color;
  context.strokeStyle = color;
};

const traceCursorPath = ({ context, x, y }: Cursor, points: number[][]) => {
  context.beginPath();
  points.forEach(([dx, dy], index) =>
    context[index ? "lineTo" : "moveTo"](x + dx, y + dy),
  );
  context.closePath();
};

const drawCursorOutline = (cursor: Cursor, color: string, width: number) => {
  const { context } = cursor;
  setPaintColor(context, color);
  context.lineWidth = width;
  context.lineJoin = "round";
  traceCursorPath(cursor, CURSOR_POINTS);
  context.stroke();
  context.fill();
};

const strokeClickRing = (
  { context, x, y }: Cursor,
  lineWidth: number,
  color: string,
) => {
  context.beginPath();
  context.arc(x, y, CLICK_RING_RADIUS, 0, 2 * Math.PI, false);
  context.lineWidth = lineWidth;
  context.strokeStyle = color;
  context.stroke();
  context.closePath();
};

const drawArrow = (cursor: Cursor, color: string, isInactive: boolean) => {
  const { context } = cursor;
  setPaintColor(context, color);
  context.lineWidth = 2;
  context.lineJoin = "round";
  traceCursorPath(cursor, isInactive ? INACTIVE_CURSOR_POINTS : CURSOR_POINTS);
  context.fill();
  if (!isInactive) {
    context.stroke();
  }
};

const drawUsernameBox = (
  context: CanvasRenderingContext2D,
  { x, y, width, height }: Box,
  background: string,
  speakingColor: string | null,
) => {
  const radius = USERNAME_BOX_RADIUS;
  if (!context.roundRect) {
    roundRect(context, x, y, width, height, radius, COLOR_WHITE);
    return;
  }
  context.beginPath();
  context.roundRect(x, y, width, height, radius);
  context.fillStyle = background;
  context.fill();
  context.strokeStyle = COLOR_WHITE;
  context.stroke();

  if (speakingColor) {
    context.beginPath();
    context.roundRect(x - 2, y - 2, width + 4, height + 4, radius);
    context.strokeStyle = speakingColor;
    context.stroke();
  }
};

// draw three vertical bars signalling someone is speaking
const drawSpeakingBars = (
  context: CanvasRenderingContext2D,
  box: Box,
  color: string,
) => {
  context.fillStyle = color;
  SPEAKING_BAR_HEIGHTS.forEach((barHeight, index) => {
    const barX = box.x + box.width + 8 + 5 * index;
    const barY = box.y + (box.height / 2 - barHeight / 2);
    context.fillRect(barX, barY, 2, barHeight);
  });
};

const drawUsername = (
  { context, x, y }: Cursor,
  username: string,
  background: string,
  speakingColor: string | null,
) => {
  context.font = USERNAME_FONT; // font has to be set before context.measureText()
  const labelX = x + CURSOR_WIDTH / 2;
  const labelY = y + CURSOR_HEIGHT + 2;
  const metrics = context.measureText(username);
  const measuredHeight =
    metrics.actualBoundingBoxDescent + metrics.actualBoundingBoxAscent;
  const textHeight = Math.max(measuredHeight, 12);

  const box: Box = {
    x: labelX - 1,
    y: labelY - 1,
    width: metrics.width + 2 + USERNAME_PADDING_X * 2 + 2,
    height: textHeight + 2 + USERNAME_PADDING_Y * 2 + 2,
  };
  drawUsernameBox(context, box, background, speakingColor);
  context.fillStyle = COLOR_CHARCOAL_BLACK;

  context.fillText(
    username,
    labelX + USERNAME_PADDING_X + 1,
    labelY +
      USERNAME_PADDING_Y +
      metrics.actualBoundingBoxAscent +
      Math.floor((textHeight - measuredHeight) / 2) +
      2,
  );

  if (speakingColor) {
    drawSpeakingBars(context, box, speakingColor);
  }
};

type RemoteCursorsParams = {
  context: CanvasRenderingContext2D;
  renderConfig: InteractiveCanvasRenderConfig;
  appState: InteractiveCanvasAppState;
  normalizedWidth: number;
  normalizedHeight: number;
};

const renderRemoteCursor = (
  params: RemoteCursorsParams,
  socketId: SocketId,
  pointer: { x: number; y: number },
) => {
  const { context, renderConfig, appState } = params;
  const collaborator = appState.collaborators.get(socketId);
  const viewportX = pointer.x - appState.offsetLeft;
  const viewportY = pointer.y - appState.offsetTop;
  const maxX = params.normalizedWidth - CURSOR_WIDTH;
  const maxY = params.normalizedHeight - CURSOR_HEIGHT;

  const isOutOfBounds =
    viewportX < 0 || viewportX > maxX || viewportY < 0 || viewportY > maxY;

  const x = clampToRange(viewportX, maxX);
  const y = clampToRange(viewportY, maxY);
  const cursor: Cursor = { context, x, y };
  const background = getClientColor(socketId, collaborator);

  context.save();
  setPaintColor(context, background);

  const userState = renderConfig.remotePointerUserStates.get(socketId);
  const isInactive =
    isOutOfBounds ||
    userState === UserIdleState.IDLE ||
    userState === UserIdleState.AWAY;

  if (isInactive) {
    context.globalAlpha = INACTIVE_CURSOR_ALPHA;
  }

  if (renderConfig.remotePointerButton.get(socketId) === "down") {
    strokeClickRing(cursor, 3, CLICK_RING_OUTER_COLOR);
    strokeClickRing(cursor, 1, background);
  }

  // TODO remove the dark theme color after we stop inverting canvas colors
  const themeSpeakingColor =
    appState.theme === THEME.DARK
      ? SPEAKING_COLOR_DARK_THEME
      : COLOR_VOICE_CALL;
  const speakingColor = collaborator?.isSpeaking ? themeSpeakingColor : null;

  if (speakingColor) {
    // cursor outline for currently speaking user
    drawCursorOutline(cursor, speakingColor, 10);
  }

  // Background (white outline) for arrow
  drawCursorOutline(cursor, COLOR_WHITE, 6);

  // Arrow
  drawArrow(cursor, background, isInactive);

  const username = renderConfig.remotePointerUsernames.get(socketId) || "";

  if (!isOutOfBounds && username) {
    drawUsername(cursor, username, background, speakingColor);
  }

  context.restore();
  context.closePath();
};

export const renderRemoteCursors = (params: RemoteCursorsParams) => {
  const { remotePointerViewportCoords } = params.renderConfig;
  // Paint remote pointers
  for (const [socketId, pointer] of remotePointerViewportCoords) {
    renderRemoteCursor(params, socketId, pointer);
  }
};
