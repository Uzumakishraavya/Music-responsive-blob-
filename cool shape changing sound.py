from threading import Thread
import numpy as np
import pyaudio
import moderngl
import pyglet
from pyglet import gl
import time

# === SHADERS ===
vertex_shader = """
#version 330
in vec2 in_position;
out vec2 uv;
void main() {
    uv = in_position * 0.5 + 0.5;
    gl_Position = vec4(in_position, 0.0, 1.0);
}
"""

fragment_shader = """
#version 330
uniform float time;
uniform float audio_amplitude;
in vec2 uv;
out vec4 fragColor;

float fluidBlob(vec2 p, float t, float amp) {
    float r = length(p);
    float theta = atan(p.y, p.x);

    // Core wave-based blob deformation
    float wave = sin(theta * 15.0 + t * 3.0) * amp * 0.25 +
                 cos(theta * 8.0 - t * 2.0) * amp * 0.15 +
                 sin(r * 20.0 + t * 1.5) * amp * 0.1;

    float baseRadius = 0.33 + wave + 0.08 * amp + 0.02 * sin(t * 2.0);

    // Ripple pulse on strong beat
    float ripple = 0.0;
    if (amp > 0.8) {
        ripple = 0.01 * sin(r * 50.0 - t * 12.0) * exp(-r * 4.0);
    }

    return smoothstep(baseRadius + ripple, baseRadius + ripple + 0.015, r);
}

// Dynamic soft color cycling
vec3 softCycleColor(float t) {
    float r = 0.3 + 0.2 * sin(t * 0.4);
    float g = 0.4 + 0.2 * sin(t * 0.6 + 2.0);
    float b = 0.5 + 0.2 * sin(t * 0.5 + 4.0);
    return vec3(r, g, b);
}

void main() {
    vec2 p = uv * 2.0 - 1.0;
    float mask = fluidBlob(p, time, audio_amplitude);

    vec3 inner = softCycleColor(time);
    vec3 outer = softCycleColor(time + 3.14); // complementary but muted

    vec3 color = mix(outer, inner, 1.0 - mask);
    color = pow(color, vec3(1.2));  // Gamma correction to reduce brightness

    fragColor = vec4(color, 1.0);
}
"""

# === AUDIO SETUP ===
CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100
amplitude = 0.0

def audio_listener():
    global amplitude
    pa = pyaudio.PyAudio()
    stream = pa.open(format=FORMAT, channels=CHANNELS, rate=RATE,
                     input=True, frames_per_buffer=CHUNK)
    while True:
        data = np.frombuffer(stream.read(CHUNK, exception_on_overflow=False), dtype=np.int16)
        amplitude = np.abs(data).mean() / 2000.0
        amplitude = min(amplitude, 1.5)

audio_thread = Thread(target=audio_listener, daemon=True)
audio_thread.start()

# === VISUALIZER WINDOW ===
class FluidBlobWindow(pyglet.window.Window):
    def __init__(self):
        super().__init__(800, 800, "Soft Reactive Fluid Blob", resizable=False)
        self.ctx = moderngl.create_context()
        self.prog = self.ctx.program(vertex_shader=vertex_shader, fragment_shader=fragment_shader)

        vertices = np.array([
            -1.0, -1.0,
             1.0, -1.0,
            -1.0,  1.0,
            -1.0,  1.0,
             1.0, -1.0,
             1.0,  1.0,
        ], dtype='f4')
        self.vbo = self.ctx.buffer(vertices.tobytes())
        self.vao = self.ctx.simple_vertex_array(self.prog, self.vbo, 'in_position')
        self.start_time = time.time()

    def on_draw(self):
        self.clear()
        self.ctx.clear(0.02, 0.02, 0.05)
        t = time.time() - self.start_time
        self.prog['time'].value = t
        self.prog['audio_amplitude'].value = amplitude
        self.vao.render()

# === RUN ===
if __name__ == "__main__":
    FluidBlobWindow()
    pyglet.app.run()
