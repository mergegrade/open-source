// -----------------------------------------------------------------------------
// ExcalidrawImageElement & related helpers
// -----------------------------------------------------------------------------

import { MIME_TYPES, SVG_NS } from "@excalidraw/common";

import type {
  AppClassProperties,
  DataURL,
  BinaryFiles,
} from "@excalidraw/excalidraw/types";

import { isInitializedImageElement } from "./typeChecks";

import type {
  ExcalidrawElement,
  FileId,
  InitializedExcalidrawImageElement,
} from "./types";

const SVG_TAG_NAME = "svg";
const DEFAULT_SVG_DIMENSION = "50";
const VIEW_BOX_SIZE_REGEX = /\d+ +\d+ +(\d+(?:\.\d+)?) +(\d+(?:\.\d+)?)/;

export const loadHTMLImageElement = (dataURL: DataURL) => {
  return new Promise<HTMLImageElement>((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = (error) => reject(error);
    image.src = dataURL;
  });
};

const cacheImage = async (
  fileId: FileId,
  fileData: BinaryFiles[string],
  imageCache: AppClassProperties["imageCache"],
) => {
  if (fileData.mimeType === MIME_TYPES.binary) {
    throw new Error("Only images can be added to ImageCache");
  }

  const imagePromise = loadHTMLImageElement(fileData.dataURL);
  const cacheEntry = {
    image: imagePromise,
    mimeType: fileData.mimeType,
  } as const;
  // store the promise immediately to indicate there's an in-progress
  // initialization
  imageCache.set(fileId, cacheEntry);

  const image = await imagePromise;

  imageCache.set(fileId, { ...cacheEntry, image });
};

/** NOTE: updates cache even if already populated with given image. Thus,
 * you should filter out the images upstream if you want to optimize this. */
export const updateImageCache = async ({
  fileIds,
  files,
  imageCache,
}: {
  fileIds: FileId[];
  files: BinaryFiles;
  imageCache: AppClassProperties["imageCache"];
}) => {
  const updatedFiles = new Map<FileId, true>();
  const erroredFiles = new Map<FileId, true>();
  const pendingUpdates: Promise<void>[] = [];

  fileIds.forEach((fileId) => {
    const fileData = files[fileId as string];
    if (!fileData || updatedFiles.has(fileId)) {
      return;
    }
    updatedFiles.set(fileId, true);
    pendingUpdates.push(
      cacheImage(fileId, fileData, imageCache).catch(() => {
        erroredFiles.set(fileId, true);
      }),
    );
  });

  await Promise.all(pendingUpdates);

  return {
    imageCache,
    /** includes errored files because they cache was updated nonetheless */
    updatedFiles,
    /** files that failed when creating HTMLImageElement */
    erroredFiles,
  };
};

export const getInitializedImageElements = (
  elements: readonly ExcalidrawElement[],
) =>
  elements.filter((element) =>
    isInitializedImageElement(element),
  ) as InitializedExcalidrawImageElement[];

export const isHTMLSVGElement = (node: Node | null): node is SVGElement => {
  // lower-casing due to XML/HTML convention differences
  // https://johnresig.com/blog/nodename-case-sensitivity
  return node?.nodeName.toLowerCase() === SVG_TAG_NAME;
};

const parseSVG = (SVGString: string) => {
  const doc = new DOMParser().parseFromString(SVGString, MIME_TYPES.svg);
  const svg = doc.querySelector(SVG_TAG_NAME);
  const errorNode = doc.querySelector("parsererror");
  if (errorNode || !isHTMLSVGElement(svg)) {
    throw new Error("Invalid SVG");
  }
  return svg;
};

const getAbsoluteDimension = (svg: SVGElement, name: "width" | "height") => {
  const value = svg.getAttribute(name);
  // Do not use % or auto values for width/height
  // to avoid scaling issues when rendering at different sizes/zoom levels
  if (value?.includes("%") || value === "auto") {
    return null;
  }
  return value;
};

const ensureDimensions = (svg: SVGElement, viewBox: string | null) => {
  const width = getAbsoluteDimension(svg, "width");
  const height = getAbsoluteDimension(svg, "height");

  if (width && height) {
    return { width, height };
  }

  const viewBoxMatch = viewBox?.match(VIEW_BOX_SIZE_REGEX);
  const dimensions = viewBoxMatch
    ? { width: viewBoxMatch[1], height: viewBoxMatch[2] }
    : {
        width: width || DEFAULT_SVG_DIMENSION,
        height: height || DEFAULT_SVG_DIMENSION,
      };

  svg.setAttribute("width", dimensions.width);
  svg.setAttribute("height", dimensions.height);

  return dimensions;
};

export const normalizeSVG = (SVGString: string) => {
  const svg = parseSVG(SVGString);

  if (!svg.hasAttribute("xmlns")) {
    svg.setAttribute("xmlns", SVG_NS);
  }

  const viewBox = svg.getAttribute("viewBox");
  const { width, height } = ensureDimensions(svg, viewBox);

  // Make sure viewBox is set
  if (!viewBox) {
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  }

  return svg.outerHTML;
};
