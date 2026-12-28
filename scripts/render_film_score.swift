import Foundation
import AVFoundation

struct LineMeta: Decodable {
    let key: String
    let startSec: Double
    let endSec: Double
}
struct Timeline: Decodable {
    let totalSec: Double
    let lines: [LineMeta]
}

struct NoteEvent {
    let time: Double
    let track: Int      // 0 = Felt Piano, 1 = Warm Pad, 2 = Cello
    let note: UInt8
    let velocity: UInt8
    let duration: Double
}

let root = "/Users/ybkim95/.gemini/antigravity/scratch/Integrity-Lab"
let tlURL = URL(fileURLWithPath: "\(root)/demos_remotion/audio/timeline.json")
let tlData = try Data(contentsOf: tlURL)
let timeline = try JSONDecoder().decode(Timeline.self, from: tlData)

let byKey = Dictionary(uniqueKeysWithValues: timeline.lines.map { ($0.key, $0) })
let totalDur = timeline.totalSec + 0.5
let tWorlds = byKey["worlds"]?.startSec ?? 16.0
let tQuestionStart = (byKey["question"]?.startSec ?? 48.0) - 0.65
let tQuestionEnd = (byKey["question"]?.endSec ?? 53.0) + 0.65
let tGuard = byKey["guard"]?.startSec ?? 70.0
let tOutro = (byKey["outro"]?.startSec ?? 86.0) - 0.3

// D major DeepMind / Anthropic minimalist felt-piano + cello + warm pad film score
// 84 BPM -> beat = 0.7143 s
let beat = 60.0 / 84.0
var events: [NoteEvent] = []

// Helper to add chord + sparse piano
func addPad(t: Double, dur: Double, notes: [UInt8], vel: UInt8) {
    for n in notes {
        events.append(NoteEvent(time: t, track: 1, note: n, velocity: vel, duration: dur))
    }
}
func addCello(t: Double, dur: Double, note: UInt8, vel: UInt8) {
    events.append(NoteEvent(time: t, track: 2, note: note, velocity: vel, duration: dur))
}
func addPiano(t: Double, dur: Double, note: UInt8, vel: UInt8) {
    events.append(NoteEvent(time: t, track: 0, note: note, velocity: vel, duration: dur))
}

// Section 1: Opening Title & Problem (0 .. tWorlds): serene D-major 4-note felt piano motif over airy pad
addPad(t: 0.1, dur: max(4.0, tWorlds - 0.2), notes: [50, 57, 62, 66], vel: 32) // D3, A3, D4, F#4
addCello(t: 0.2, dur: max(4.0, tWorlds * 0.52), note: 38, vel: 42)             // D2
addCello(t: tWorlds * 0.52, dur: max(3.0, tWorlds * 0.48), note: 35, vel: 40) // B1
let openingMotif: [(Double, UInt8, UInt8)] = [
    (0.45, 62, 46), (1.35, 66, 44), (2.30, 69, 48), (3.55, 76, 42),
    (5.80, 74, 42), (7.10, 69, 40), (8.60, 66, 38), (10.50, 64, 40),
    (12.20, 62, 38), (13.90, 69, 42),
]
for (ot, on, ov) in openingMotif where ot < tWorlds - 0.8 {
    addPiano(t: ot, dur: 2.6, note: on, vel: ov)
}

// Section 2: Focused 84 BPM muted felt-piano ostinato (tWorlds .. tQuestionStart)
// Progression: Dmaj7 -> Bm7 -> Gmaj7 -> Asus4 (4 beats each)
let prog1: [(bass: UInt8, pad: [UInt8], arp: [UInt8])] = [
    (38, [50, 57, 61, 66], [62, 66, 69, 73, 69, 66, 74, 69]),  // Dmaj7
    (35, [47, 54, 57, 62], [59, 62, 66, 69, 66, 62, 71, 66]),  // Bm7
    (43, [43, 50, 54, 59], [55, 59, 62, 66, 62, 59, 67, 62]),  // Gmaj7
    (45, [45, 52, 57, 62], [57, 62, 64, 69, 64, 62, 69, 64]),  // Asus4
]
var t = tWorlds
var barIdx = 0
while t < tQuestionStart - 0.6 {
    let ch = prog1[barIdx % prog1.count]
    let barDur = min(beat * 4.0, tQuestionStart - t)
    if barDur > 0.8 {
        addPad(t: t, dur: barDur + 0.15, notes: ch.pad, vel: 28)
        addCello(t: t, dur: barDur + 0.10, note: ch.bass, vel: 44)
        for s in 0..<8 {
            let st = t + Double(s) * (beat * 0.5)
            if st >= tQuestionStart - 0.4 { break }
            let vel: UInt8 = (s % 4 == 0) ? 48 : ((s % 2 == 0) ? 40 : 34)
            addPiano(t: st, dur: beat * 1.4, note: ch.arp[s], vel: vel)
        }
    }
    t += beat * 4.0
    barIdx += 1
}

// Section 3: The Question Hush (tQuestionStart .. tQuestionEnd): pulse STOPS, suspended low cello B1 + whisper pad
let qDur = max(2.5, tQuestionEnd - tQuestionStart)
addCello(t: tQuestionStart + 0.15, dur: qDur, note: 35, vel: 48) // Deep held B1
addPad(t: tQuestionStart + 0.25, dur: qDur, notes: [47, 54, 62], vel: 22)
addPiano(t: tQuestionStart + 0.20, dur: 3.4, note: 66, vel: 36)  // Single hanging F#4

// Section 4: Forensic Clarity -> Rising Guard Resolution (tQuestionEnd .. tOutro)
let prog2: [(bass: UInt8, pad: [UInt8], arp: [UInt8])] = [
    (43, [43, 50, 54, 59], [59, 62, 66, 71, 66, 62, 74, 66]),  // Gmaj7 (warm lift)
    (45, [45, 52, 57, 61], [61, 64, 69, 73, 69, 64, 76, 69]),  // A6
    (35, [47, 54, 57, 62], [62, 66, 69, 74, 69, 66, 73, 69]),  // Bm7
    (38, [50, 57, 61, 66], [62, 66, 69, 76, 74, 69, 73, 66]),  // Dmaj9
]
t = tQuestionEnd + 0.15
barIdx = 0
while t < tOutro - 0.5 {
    let ch = prog2[barIdx % prog2.count]
    let barDur = min(beat * 4.0, tOutro - t)
    let isLift = t >= tGuard - 0.5
    if barDur > 0.8 {
        addPad(t: t, dur: barDur + 0.2, notes: ch.pad, vel: isLift ? 38 : 30)
        addCello(t: t, dur: barDur + 0.15, note: ch.bass, vel: isLift ? 52 : 45)
        for s in 0..<8 {
            let st = t + Double(s) * (beat * 0.5)
            if st >= tOutro - 0.3 { break }
            let baseVel: UInt8 = isLift ? 52 : 44
            let vel: UInt8 = (s % 4 == 0) ? baseVel : ((s % 2 == 0) ? baseVel - 7 : baseVel - 12)
            addPiano(t: st, dur: beat * 1.6, note: ch.arp[s], vel: vel)
        }
    }
    t += beat * 4.0
    barIdx += 1
}

// Section 5: Serene Closing Resolution (tOutro .. totalDur): sustained Dmaj9 + gentle 4-note felt piano tail
let outroDur = max(3.5, totalDur - tOutro - 0.3)
addCello(t: tOutro, dur: outroDur, note: 38, vel: 46)                     // D2
addPad(t: tOutro, dur: outroDur, notes: [50, 57, 61, 66, 69], vel: 34)    // Dmaj9
addPiano(t: tOutro + 0.15, dur: 4.0, note: 62, vel: 44)                   // D4
addPiano(t: tOutro + 0.95, dur: 3.8, note: 66, vel: 42)                   // F#4
addPiano(t: tOutro + 1.80, dur: 3.8, note: 69, vel: 40)                   // A4
addPiano(t: tOutro + 2.85, dur: 4.5, note: 76, vel: 36)                   // E5
addPiano(t: tOutro + 4.10, dur: 4.5, note: 74, vel: 32)                   // D5 final resolution

// Render offline using AVAudioEngine + macOS CoreAudio studio soundbank
let engine = AVAudioEngine()
let piano = AVAudioUnitSampler()
let pad = AVAudioUnitSampler()
let cello = AVAudioUnitSampler()
let reverb = AVAudioUnitReverb()
reverb.loadFactoryPreset(.mediumHall2)
reverb.wetDryMix = 34.0

engine.attach(piano)
engine.attach(pad)
engine.attach(cello)
engine.attach(reverb)

let format = AVAudioFormat(standardFormatWithSampleRate: 48000.0, channels: 2)!
engine.connect(piano, to: reverb, format: format)
engine.connect(pad, to: reverb, format: format)
engine.connect(cello, to: reverb, format: format)
engine.connect(reverb, to: engine.mainMixerNode, format: format)

let dlsURL = URL(fileURLWithPath: "/System/Library/Components/CoreAudio.component/Contents/Resources/gs_instruments.dls")
try piano.loadSoundBankInstrument(at: dlsURL, program: 0, bankMSB: UInt8(kAUSampler_DefaultMelodicBankMSB), bankLSB: 0)   // Acoustic Grand Piano (felt EQ in post)
try pad.loadSoundBankInstrument(at: dlsURL, program: 49, bankMSB: UInt8(kAUSampler_DefaultMelodicBankMSB), bankLSB: 0)    // Slow Strings (warm whisper bed)
try cello.loadSoundBankInstrument(at: dlsURL, program: 0, bankMSB: UInt8(kAUSampler_DefaultMelodicBankMSB), bankLSB: 0)   // Soft low piano bass (zero GM synth buzz)

piano.volume = 0.85
pad.volume = 0.22
cello.volume = 0.55

let maxFrames: AVAudioFrameCount = 512
try engine.enableManualRenderingMode(.offline, format: format, maximumFrameCount: maxFrames)
try engine.start()

let outURL = URL(fileURLWithPath: "\(root)/demos_remotion/audio/score_raw.wav")
let outFile = try AVAudioFile(forWriting: outURL, settings: [
    AVFormatIDKey: kAudioFormatLinearPCM,
    AVSampleRateKey: 48000.0,
    AVNumberOfChannelsKey: 2,
    AVLinearPCMBitDepthKey: 16,
    AVLinearPCMIsFloatKey: false,
    AVLinearPCMIsBigEndianKey: false,
])

// Build sorted note-on / note-off queue in sample frames
struct MidiAction {
    let frame: Int64
    let isOn: Bool
    let track: Int
    let note: UInt8
    let vel: UInt8
}
var actions: [MidiAction] = []
for ev in events {
    let fOn = Int64(ev.time * 48000.0)
    let fOff = Int64((ev.time + ev.duration) * 48000.0)
    actions.append(MidiAction(frame: fOn, isOn: true, track: ev.track, note: ev.note, vel: ev.velocity))
    actions.append(MidiAction(frame: fOff, isOn: false, track: ev.track, note: ev.note, vel: 0))
}
actions.sort { $0.frame < $1.frame }

let totalFrames = Int64(totalDur * 48000.0)
let buf = AVAudioPCMBuffer(pcmFormat: engine.manualRenderingFormat, frameCapacity: maxFrames)!
var curFrame: Int64 = 0
var idx = 0
let samplers = [piano, pad, cello]

while curFrame < totalFrames {
    let chunk = AVAudioFrameCount(min(Int64(maxFrames), totalFrames - curFrame))
    let nextFrame = curFrame + Int64(chunk)
    while idx < actions.count && actions[idx].frame < nextFrame {
        let act = actions[idx]
        if act.isOn {
            samplers[act.track].startNote(act.note, withVelocity: act.vel, onChannel: 0)
        } else {
            samplers[act.track].stopNote(act.note, onChannel: 0)
        }
        idx += 1
    }
    let status = try engine.renderOffline(chunk, to: buf)
    if status == .success {
        try outFile.write(from: buf)
    } else if status == .error {
        fatalError("Offline audio render error")
    }
    curFrame = nextFrame
}

engine.stop()
print("Rendered studio CoreAudio film score: \(outURL.path) (\(String(format: "%.2f", totalDur))s, \(events.count) musical events)")
