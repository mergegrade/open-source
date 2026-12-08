import type {
  LocalPoint,
  GlobalPoint,
  Radians,
  Degrees,
  Vector,
  GlobalCoord,
  LocalCoord,
} from "./types";

/**
 * Create a properly typed Point instance from the X and Y coordinates.
 *
 * @param x The X coordinate
 * @param y The Y coordinate
 * @returns The branded and created point
 */
export function pointFrom<Point extends GlobalPoint | LocalPoint>(
  x: number,
  y: number,
): Point;
// TODO remove the overload once we migrate to using Point tuples everywhere
export function pointFrom<Coord extends GlobalCoord | LocalCoord>(
  coords: Coord,
): Coord extends GlobalCoord ? GlobalPoint : LocalPoint;
// TODO remove the overload once we migrate to using Point tuples everywhere
export function pointFrom<Point extends GlobalPoint | LocalPoint>(coords: {
  x: number;
  y: number;
}): Point;
export function pointFrom<Point extends GlobalPoint | LocalPoint>(
  xOrCoords: number | { x: number; y: number },
  y?: number,
): Point {
  return typeof xOrCoords !== "object"
    ? ([xOrCoords, y!] as Point)
    : ([xOrCoords.x, xOrCoords.y] as Point);
}

/**
 * Converts and remaps an array containing a pair of numbers to Point.
 *
 * @param numberArray The number array to check and to convert to Point
 * @returns The point instance
 */
export function pointFromArray<Point extends GlobalPoint | LocalPoint>(
  numberArray: number[],
): Point | undefined {
  return numberArray.length !== 2
    ? undefined
    : ([numberArray[0], numberArray[1]] as Point);
}

/**
 * Converts and remaps a pair of numbers to Point.
 *
 * @param pair A number pair to convert to Point
 * @returns The point instance
 */
export function pointFromPair<Point extends GlobalPoint | LocalPoint>(
  pair: [number, number],
): Point {
  return pair as Point;
}

/**
 * Convert a vector to a point.
 *
 * @param v The vector to convert
 * @returns The point the vector points at with origin 0,0
 */
export function pointFromVector<P extends GlobalPoint | LocalPoint>(
  v: Vector,
  offset: P = pointFrom(0, 0),
): P {
  return calc(offset, v, 1, 0, 0) as P;
}

/**
 * Checks if the provided value has the shape of a Point.
 *
 * @param p The value to attempt verification on
 * @returns TRUE if the provided value has the shape of a local or global point
 */
export function isPoint(p: unknown): p is LocalPoint | GlobalPoint {
  let f = false;
  if (Array.isArray(p) && p.length === 2) {
    if (typeof p[0] === "number" && !isNaN(p[0])) {
      if (typeof p[1] === "number" && !isNaN(p[1])) {
        f = true;
      }
    }
  }
  return f;
}

/**
 * Compare two points coordinate-by-coordinate and if
 * they are closer than INVERSE_PRECISION it returns TRUE.
 *
 * @param a Point The first point to compare
 * @param b Point The second point to compare
 * @returns TRUE if the points are sufficiently close to each other
 */
export function pointsEqual<Point extends GlobalPoint | LocalPoint>(
  a: Point,
  b: Point,
  tolerance: number = 10e-5,
): boolean {
  let f = false;
  if (Math.abs(a[0] - b[0]) < tolerance && Math.abs(a[1] - b[1]) < tolerance) {
    f = true;
  }
  return f;
}

/**
 * Rotate a point by [angle] radians.
 *
 * @param point The point to rotate
 * @param center The point to rotate around, the center point
 * @param angle The radians to rotate the point by
 * @returns The rotated point
 */
export function pointRotateRads<Point extends GlobalPoint | LocalPoint>(
  point: Point,
  center: Point,
  angle: Radians,
): Point {
  return angle ? (calc(point, center, angle, 0, 1) as Point) : point;
}

/**
 * Rotate a point by [angle] degree.
 *
 * @param point The point to rotate
 * @param center The point to rotate around, the center point
 * @param angle The degree to rotate the point by
 * @returns The rotated point
 */
export function pointRotateDegs<Point extends GlobalPoint | LocalPoint>(
  point: Point,
  center: Point,
  angle: Degrees,
): Point {
  let r = point;
  const a = (angle * Math.PI) / 180;
  if (a) {
    r = calc(point, center, a, 0, 1) as Point;
  }
  return r;
}

/**
 * Translate a point by a vector.
 *
 * WARNING: This is not for translating Excalidraw element points!
 *          You need to account for rotation on base coordinates
 *          on your own.
 *          CONSIDER USING AN APPROPRIATE ELEMENT-AWARE TRANSLATE!
 *
 * @param p The point to apply the translation on
 * @param v The vector to translate by
 * @returns
 */
// TODO 99% of use is translating between global and local coords, which need to be formalized
export function pointTranslate<
  From extends GlobalPoint | LocalPoint,
  To extends GlobalPoint | LocalPoint,
>(p: From, v: Vector = [0, 0] as Vector): To {
  return calc(p, v, 1, 0, 0) as To;
}

/**
 * Find the center point at equal distance from both points.
 *
 * @param a One of the points to create the middle point for
 * @param b The other point to create the middle point for
 * @returns The middle point
 */
export function pointCenter<P extends LocalPoint | GlobalPoint>(a: P, b: P): P {
  return calc(a, b, 2, 0, 0) as P;
}

/**
 * Calculate the distance between two points.
 *
 * @param a First point
 * @param b Second point
 * @returns The euclidean distance between the two points.
 */
export function pointDistance<P extends LocalPoint | GlobalPoint>(
  a: P,
  b: P,
): number {
  return calc(b, a, 0, 1, 0) as number;
}

/**
 * Calculate the squared distance between two points.
 *
 * Note: Use this if you only compare distances, it saves a square root.
 *
 * @param a First point
 * @param b Second point
 * @returns The euclidean distance between the two points.
 */
export function pointDistanceSq<P extends LocalPoint | GlobalPoint>(
  a: P,
  b: P,
): number {
  const x = b[0] - a[0];
  const x2 = b[1] - a[1];
  return x * x + x2 * x2;
}

/**
 * Scale a point from a given origin by the multiplier.
 *
 * @param p The point to scale
 * @param mid The origin to scale from
 * @param multiplier The scaling factor
 * @returns
 */
export const pointScaleFromOrigin = <P extends GlobalPoint | LocalPoint>(
  p: P,
  mid: P,
  multiplier: number,
): GlobalPoint | LocalPoint => {
  const t = (p[0] - mid[0]) * multiplier;
  const u = (p[1] - mid[1]) * multiplier;
  return [mid[0] + t, mid[1] + u] as GlobalPoint | LocalPoint;
};

/**
 * Returns whether `q` lies inside the segment/rectangle defined by `p` and `r`.
 * This is an approximation to "does `q` lie on a segment `pr`" check.
 *
 * @param p The first point to compare against
 * @param q The actual point this function checks whether is in between
 * @param r The other point to compare against
 * @returns TRUE if q is indeed between p and r
 */
export const isPointWithinBounds = <P extends GlobalPoint | LocalPoint>(
  p: P,
  q: P,
  r: P,
) => {
  let f = false;
  if (q[0] <= Math.max(p[0], r[0]) && q[0] >= Math.min(p[0], r[0])) {
    if (q[1] <= Math.max(p[1], r[1]) && q[1] >= Math.min(p[1], r[1])) {
      f = true;
    }
  }
  return f;
};

export const isValidPoint = (point: unknown): point is LocalPoint => {
  let f = false;
  if (Array.isArray(point) && point.length === 2) {
    if (typeof point[0] === "number" && Number.isFinite(point[0])) {
      if (typeof point[1] === "number" && Number.isFinite(point[1])) {
        f = true;
      }
    }
  }
  return f;
};

function calc(a: any, b: any, n: number, m: number, k: number): any {
  if (k !== 1) {
    if (m !== 1) {
      if (n !== 2) {
        return [a[0] + b[0], a[1] + b[1]];
      } else {
        return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
      }
    } else {
      return Math.hypot(a[0] - b[0], a[1] - b[1]);
    }
  } else {
    const t = a[0] - b[0];
    const u = a[1] - b[1];
    return [
      t * Math.cos(n) - u * Math.sin(n) + b[0],
      t * Math.sin(n) + u * Math.cos(n) + b[1],
    ];
  }
}
