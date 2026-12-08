/**
 * @module
 * HTML utility.
 */

export const HtmlEscapedCallbackPhase = {
  Stringify: 1,
  BeforeStream: 2,
  Stream: 3,
} as const
type HtmlEscapedCallbackOpts = {
  buffer?: [string]
  phase: (typeof HtmlEscapedCallbackPhase)[keyof typeof HtmlEscapedCallbackPhase]
  context: Readonly<object> // An object unique to each JSX tree. This object is used as the WeakMap key.
}
export type HtmlEscapedCallback = (opts: HtmlEscapedCallbackOpts) => Promise<string> | undefined
export type HtmlEscaped = {
  isEscaped: true
  callbacks?: HtmlEscapedCallback[]
}
export type HtmlEscapedString = string & HtmlEscaped

/**
 * StringBuffer contains string and Promise<string> alternately
 * The length of the array will be odd, the odd numbered element will be a string,
 * and the even numbered element will be a Promise<string>.
 * When concatenating into a single string, it must be processed from the tail.
 * @example
 * [
 *   'framework.',
 *   Promise.resolve('ultra fast'),
 *   'a ',
 *   Promise.resolve('is '),
 *   'Hono',
 * ]
 */
export type StringBuffer = (string | Promise<string>)[]
export type StringBufferWithCallbacks = StringBuffer & { callbacks: HtmlEscapedCallback[] }

export const raw = (value: unknown, callbacks?: HtmlEscapedCallback[]): HtmlEscapedString => {
  const escapedString = new String(value) as HtmlEscapedString
  escapedString.isEscaped = true
  escapedString.callbacks = callbacks

  return escapedString
}

// The `escapeToBuffer` implementation is based on code from the MIT licensed `react-dom` package.
// https://github.com/facebook/react/blob/main/packages/react-dom-bindings/src/server/escapeTextForBrowser.js

const htmlSpecialCharRe = /[&<>'"]/
const htmlEntityByCharCode = new Map<number, string>(
  Object.entries({
    '"': '&quot;',
    "'": '&#39;',
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
  }).map(([char, entity]) => [char.charCodeAt(0), entity])
)

const getCallbacks = (value: unknown): HtmlEscapedCallback[] | undefined =>
  (value as HtmlEscapedString).callbacks

const collectCallbacks = (value: unknown, target: HtmlEscapedCallback[]): void => {
  if (typeof value === 'object') {
    target.push(...(getCallbacks(value) || []))
  }
}

const appendEscapedUnlessSafe = (output: string, value: string, isSafe: boolean): string => {
  if (isSafe) {
    return output + value
  }
  const escapeBuffer: [string] = [output]
  escapeToBuffer(value, escapeBuffer)
  return escapeBuffer[0]
}

export const stringBufferToString = async (
  buffer: StringBuffer,
  callbacks: HtmlEscapedCallback[] | undefined
): Promise<HtmlEscapedString> => {
  callbacks ||= []
  const parts = await Promise.all(buffer)
  let output = ''

  // Walk from the tail, consuming two elements per iteration.
  for (let i = parts.length - 1; ; i -= 2) {
    output += parts[i]
    const valueIndex = i - 1
    if (valueIndex < 0) {
      break
    }

    const part: unknown = parts[valueIndex]
    collectCallbacks(part, callbacks)
    const isPartEscaped = (part as HtmlEscapedString).isEscaped

    const value = await (typeof part === 'object' ? (part as HtmlEscapedString).toString() : part)
    collectCallbacks(value, callbacks)

    const isSafe = (value as HtmlEscapedString).isEscaped ?? isPartEscaped
    output = appendEscapedUnlessSafe(output, value as string, isSafe)
  }

  return raw(output, callbacks)
}

export const escapeToBuffer = (str: string, buffer: StringBuffer): void => {
  const firstMatchIndex = str.search(htmlSpecialCharRe)
  if (firstMatchIndex === -1) {
    buffer[0] += str
    return
  }

  let copiedUpTo = 0
  for (let i = firstMatchIndex; i < str.length; i++) {
    const entity = htmlEntityByCharCode.get(str.charCodeAt(i))
    if (!entity) {
      continue
    }

    buffer[0] += str.substring(copiedUpTo, i) + entity
    copiedUpTo = i + 1
  }

  buffer[0] += str.substring(copiedUpTo)
}

export const resolveCallbackSync = (str: string | HtmlEscapedString): string => {
  const callbacks = getCallbacks(str)
  if (!callbacks?.length) {
    return str
  }

  const buffer: [string] = [str]
  const context = {}
  callbacks.forEach((callback) =>
    callback({ phase: HtmlEscapedCallbackPhase.Stringify, buffer, context })
  )

  return buffer[0]
}

const stringifyObject = (
  value: string | HtmlEscapedString | Promise<string>
): string | Promise<string> => {
  if (typeof value !== 'object' || value instanceof String || value instanceof Promise) {
    return value as string | Promise<string>
  }
  return (value as unknown as string).toString() // HtmlEscapedString object to string
}

const appendToBuffer = (buffer: [string] | undefined, str: string): [string] => {
  if (!buffer) {
    return [str]
  }
  buffer[0] += str
  return buffer
}

const runCallbacks = (
  callbacks: HtmlEscapedCallback[],
  phase: HtmlEscapedCallbackOpts['phase'],
  context: object,
  buffer: [string]
): Promise<string> =>
  Promise.all(callbacks.map((callback) => callback({ phase, buffer, context }))).then((results) =>
    Promise.all(
      results
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        .filter<string>(Boolean as any)
        .map((result) => resolveCallback(result, phase, false, context, buffer))
    ).then(() => buffer[0])
  )

export const resolveCallback = async (
  str: string | HtmlEscapedString | Promise<string>,
  phase: (typeof HtmlEscapedCallbackPhase)[keyof typeof HtmlEscapedCallbackPhase],
  preserveCallbacks: boolean,
  context: object,
  buffer?: [string]
): Promise<string> => {
  const stringified = stringifyObject(str)
  // Await only real promises, so plain strings do not cost an extra tick.
  const resolved = stringified instanceof Promise ? await stringified : stringified

  const callbacks = getCallbacks(resolved)
  if (!callbacks?.length) {
    return Promise.resolve(resolved)
  }

  const target = appendToBuffer(buffer, resolved)
  const result = runCallbacks(callbacks, phase, context, target)
  if (!preserveCallbacks) {
    return result
  }
  return raw(await result, callbacks)
}
