import { useEffect, useRef, useState } from 'react'

const MESSAGES = {
  'not-allowed': 'Microphone permission was denied. Allow it in your browser settings, or type instead.',
  'service-not-allowed': 'This browser blocked speech recognition. You can type instead.',
  'audio-capture': 'No microphone was found. You can type instead.',
  network: 'Speech recognition needs a network connection. You can type instead.',
  'no-speech': 'No speech was heard. Press Speak to try again.',
}

/** Browser speech-to-text and text-to-speech; `canListen`/`canSpeak` are false where unsupported. */
export function useVoice({ onText, onError }) {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition
  const canSpeak = 'speechSynthesis' in window && 'SpeechSynthesisUtterance' in window
  const [listening, setListening] = useState(false)
  const [speaking, setSpeaking] = useState(false)
  const recognition = useRef(null)
  const enabled = useRef(false)

  const stopListening = () => {
    const r = recognition.current
    recognition.current = null
    if (r) { r.onresult = r.onerror = r.onend = null; r.abort() }
    setListening(false)
  }
  const read = (text) => {
    if (!canSpeak) return
    window.speechSynthesis.cancel()
    const utterance = new window.SpeechSynthesisUtterance(text.replace(/[*_`#>]/g, ''))
    utterance.onerror = (e) => !['interrupted', 'canceled'].includes(e.error) && onError('Could not read the reply aloud. It is shown as text above.')
    window.speechSynthesis.speak(utterance)
  }
  const say = (text) => { if (enabled.current) read(text) }
  const toggleSpeaking = (latest) => {
    enabled.current = !enabled.current
    setSpeaking(enabled.current)
    if (!enabled.current) window.speechSynthesis.cancel()
    else if (latest) read(latest)
  }
  const toggleListening = () => {
    if (listening) return recognition.current?.stop() // stop() still delivers the final words
    if (window.isSecureContext === false) return onError('Voice input needs https or localhost. You can type instead.')
    if (canSpeak) window.speechSynthesis.cancel() // don't transcribe the AI's own voice
    const r = new Recognition()
    r.continuous = true
    r.lang = navigator.language || 'en-US'
    r.onresult = (e) => onText(Array.from(e.results).slice(e.resultIndex).map((x) => x[0].transcript).join(' '))
    r.onerror = (e) => e.error !== 'aborted' && onError(MESSAGES[e.error] || `Voice input failed (${e.error}). You can type instead.`)
    r.onend = () => { recognition.current = null; setListening(false) }
    recognition.current = r
    onError('')
    try { r.start(); setListening(true) } catch { recognition.current = null; onError('Could not start voice input.') }
  }
  useEffect(() => () => {
    stopListening()
    if (canSpeak) window.speechSynthesis.cancel()
  }, []) // eslint-disable-line

  return { canListen: !!Recognition, canSpeak, listening, speaking, toggleListening, toggleSpeaking, stopListening, say }
}
