export interface Accept {
  type: string
  params: Record<string, string>
  q: number
}

const SPACE = 32
const TAB = 9
const LINE_FEED = 10
const CARRIAGE_RETURN = 13
const DOUBLE_QUOTE = 34
const COMMA = 44
const SEMICOLON = 59
const EQUALS = 61
const BACKSLASH = 92

const ESCAPED_CHAR_PATTERN = /\\(.)/g
const MIN_QUALITY = 0
const MAX_QUALITY = 1

interface ParsedParam {
  nextIndex: number
  key?: string
  value?: string
  hasNext: boolean
}

interface ParsedAcceptValue {
  nextIndex: number
  accept?: Accept
}

const isWhitespace = (char: number): boolean =>
  char === SPACE || char === TAB || char === LINE_FEED || char === CARRIAGE_RETURN

const isDelimiter = (char: number): boolean => char === SEMICOLON || char === COMMA

const skipWhitespace = (header: string, index: number): number => {
  while (index < header.length && isWhitespace(header.charCodeAt(index))) {
    index++
  }
  return index
}

const trimEndIndex = (header: string, index: number): number => {
  while (index > 0 && isWhitespace(header.charCodeAt(index - 1))) {
    index--
  }
  return index
}

const sliceTrimmedEnd = (header: string, start: number, end: number): string =>
  header.slice(start, trimEndIndex(header, end))

const findChar = (header: string, index: number, matches: (char: number) => boolean): number => {
  while (index < header.length && !matches(header.charCodeAt(index))) {
    index++
  }
  return index
}

// Like findChar, but tracks quoted strings. The result can exceed header.length
// when the header ends with an escape inside quotes.
const findCharTrackingQuotes = (
  header: string,
  index: number,
  matches: (char: number, inQuotes: boolean) => boolean
): number => {
  let inQuotes = false
  while (index < header.length) {
    const char = header.charCodeAt(index)
    if (inQuotes && char === BACKSLASH) {
      // '\' => escape
      index += 2
      continue
    }
    if (matches(char, inQuotes)) {
      return index
    }
    if (char === DOUBLE_QUOTE) {
      // '"' => toggle quotes
      inQuotes = !inQuotes
    }
    index++
  }
  return index
}

const skipInvalidParam = (header: string, index: number): ParsedParam => {
  const end = findChar(header, index, isDelimiter)
  if (end >= header.length) {
    return { nextIndex: end, hasNext: false }
  }
  // ';' => next param, ',' => next accept value
  return { nextIndex: end + 1, hasNext: header.charCodeAt(end) === SEMICOLON }
}

const skipInvalidAcceptValue = (header: string, index: number): number => {
  const end = findCharTrackingQuotes(
    header,
    index,
    (char, inQuotes) => !inQuotes && char === COMMA
  )
  // ',' => next accept value
  return end < header.length ? end + 1 : end
}

const unescapeQuoted = (quoted: string): string =>
  quoted.includes('\\') ? quoted.replace(ESCAPED_CHAR_PATTERN, '$1') : quoted

const parseClosedQuotedValue = (
  header: string,
  key: string,
  openIndex: number,
  closeIndex: number
): ParsedParam => {
  const afterQuote = skipWhitespace(header, closeIndex + 1)
  const delimiter = header.charCodeAt(afterQuote)
  if (afterQuote < header.length && !isDelimiter(delimiter)) {
    // not ';' or ',' => invalid trailing chars
    return { ...skipInvalidParam(header, afterQuote), key }
  }

  const value = unescapeQuoted(header.slice(openIndex + 1, closeIndex))
  // ',' => end of accept value, ';' => has next param
  const nextIndex = isDelimiter(delimiter) ? afterQuote + 1 : afterQuote
  return { nextIndex, key, value, hasNext: delimiter === SEMICOLON }
}

// A value ends at a closing quote, or at a delimiter outside quotes
const isEndOfValue = (char: number, inQuotes: boolean): boolean =>
  inQuotes ? char === DOUBLE_QUOTE : isDelimiter(char)

const parseParamValue = (header: string, key: string, valueStart: number): ParsedParam => {
  const end = findCharTrackingQuotes(header, valueStart, isEndOfValue)
  const endChar = header.charCodeAt(end)

  if (endChar === DOUBLE_QUOTE) {
    // '"' => end of quotes
    return parseClosedQuotedValue(header, key, valueStart, end)
  }

  // ';' or ',' => end of value
  const value = sliceTrimmedEnd(header, valueStart, end)
  const nextIndex = isDelimiter(endChar) ? end + 1 : end
  // ';' => has next param
  return { nextIndex, key, value, hasNext: endChar === SEMICOLON }
}

const parseParam = (header: string, index: number): ParsedParam => {
  const keyStart = skipWhitespace(header, index)
  const keyEnd = findChar(header, keyStart, (char) => char === EQUALS || isDelimiter(char))
  if (keyEnd >= header.length) {
    return { nextIndex: keyEnd, hasNext: false }
  }

  const keyTerminator = header.charCodeAt(keyEnd)
  if (keyTerminator !== EQUALS) {
    // invalid empty param: ';' => continue parsing params, ',' => move to next accept value
    return { nextIndex: keyEnd + 1, hasNext: keyTerminator === SEMICOLON }
  }

  // '=' => end of key
  const key = sliceTrimmedEnd(header, keyStart, keyEnd)
  const valueStart = skipWhitespace(header, keyEnd + 1)
  if (header.charCodeAt(valueStart) === EQUALS) {
    // '=' is invalid as a value, so return undefined
    return { ...skipInvalidParam(header, valueStart + 1), key }
  }

  return parseParamValue(header, key, valueStart)
}

// Adds each valid param to `params` and returns the index after the last one
const parseParams = (header: string, index: number, params: Accept['params']): number => {
  let hasNext = true
  while (hasNext && index < header.length) {
    const param = parseParam(header, index)
    if (param.key && param.value) {
      params[param.key] = param.value
    }
    index = param.nextIndex
    hasNext = param.hasNext
  }
  return index
}

const createAccept = (type: string): Accept => ({ type, params: {}, q: MAX_QUALITY })

const parseAcceptValue = (header: string, index: number): ParsedAcceptValue => {
  const typeStart = skipWhitespace(header, index)
  const typeEnd = findChar(header, typeStart, isDelimiter)
  const type = sliceTrimmedEnd(header, typeStart, typeEnd)
  const accept = type ? createAccept(type) : undefined

  // ';' or ',' => end of type
  if (typeEnd >= header.length) {
    return { nextIndex: header.length, accept }
  }
  if (header.charCodeAt(typeEnd) === COMMA) {
    // ',' => end of value
    return { nextIndex: typeEnd + 1, accept }
  }
  if (!accept) {
    return { nextIndex: skipInvalidAcceptValue(header, typeEnd + 1) }
  }

  return { nextIndex: parseParams(header, typeEnd + 1, accept.params), accept }
}

const parseQuality = (rawQuality?: string): number => {
  if (rawQuality === undefined || rawQuality === '') {
    return MAX_QUALITY
  }
  if (rawQuality === 'NaN') {
    return MIN_QUALITY
  }

  const quality = Number(rawQuality)
  if (quality === -Infinity) {
    return MIN_QUALITY
  }
  if (Number.isNaN(quality) || quality < MIN_QUALITY || quality > MAX_QUALITY) {
    return MAX_QUALITY
  }

  return quality
}

export const parseAccept = (acceptHeader: string): Accept[] => {
  if (!acceptHeader) {
    return []
  }

  const accepts: Accept[] = []
  let index = 0
  let requiresSort = false // in many cases, accept values are already sorted by quality (e.g. "text/html, application/json;q=0.9, */*;q=0.8")
  while (index < acceptHeader.length) {
    const { nextIndex, accept } = parseAcceptValue(acceptHeader, index)
    index = nextIndex
    if (!accept) {
      continue
    }

    accept.q = parseQuality(accept.params.q)
    const previous = accepts[accepts.length - 1]
    if (previous && previous.q < accept.q) {
      // find higher quality accept value, so we need to sort
      requiresSort = true
    }
    accepts.push(accept)
  }
  if (requiresSort) {
    accepts.sort((a, b) => b.q - a.q)
  }

  return accepts
}
