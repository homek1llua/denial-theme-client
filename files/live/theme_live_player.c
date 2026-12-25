/* Plays a video as Denial's wallpaper, and its subject alone on a second,
 * see-through surface that the lock screen draws over its clock.
 * theme_live_player VIDEO [MASK [DIM]]: DIM, 0 to 1, darkens the subject as the
 * lock screen does its wallpaper; both videos have the same number of frames;
 * white in the mask is the subject. SIGHUP reads the mask again. build.sh
 * compiles it. */
#define _GNU_SOURCE
#include "layer-shell.h"
#include "viewporter.h"
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <errno.h>
#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
#include <libavutil/imgutils.h>
#include <poll.h>
#include <signal.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <wayland-client.h>
#include <wayland-egl.h>

static void die(const char *what) {
  fprintf(stderr, "theme_live_player: %s\n", what);
  exit(1);
}
static double now(void) {
  struct timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  return t.tv_sec + t.tv_nsec / 1e9;
}

/* one video, endlessly
 * shortcut: decoded by the processor, a sixth of a fast core; use /dev/video32
 * (see theme-venc) if that drains the battery */
struct film {
  AVFormatContext *in;
  AVCodecContext *codec;
  AVPacket *packet;
  AVFrame *frame;
  int stream;
  long at; /* the number of the frame in hand */
  double rate;
};

static bool film_open(struct film *f, const char *path, int threads) {
  *f = (struct film){.at = -1};
  const AVCodec *decoder;
  if (avformat_open_input(&f->in, path, NULL, NULL) < 0 ||
      avformat_find_stream_info(f->in, NULL) < 0)
    return false;
  if ((f->stream = av_find_best_stream(f->in, AVMEDIA_TYPE_VIDEO, -1, -1,
                                       &decoder, 0)) < 0)
    return false;
  AVStream *s = f->in->streams[f->stream];
  f->rate = av_q2d(s->avg_frame_rate.num ? s->avg_frame_rate : s->r_frame_rate);
  f->codec = avcodec_alloc_context3(decoder);
  avcodec_parameters_to_context(f->codec, s->codecpar);
  f->codec->thread_count = threads;
  if (avcodec_open2(f->codec, decoder, NULL) < 0)
    return false;
  f->packet = av_packet_alloc();
  f->frame = av_frame_alloc();
  return true;
}

static void film_close(struct film *f) {
  av_frame_free(&f->frame);
  av_packet_free(&f->packet);
  avcodec_free_context(&f->codec);
  avformat_close_input(&f->in);
}

static void film_rewind(struct film *f) {
  av_seek_frame(f->in, f->stream, 0, AVSEEK_FLAG_BACKWARD);
  avcodec_flush_buffers(f->codec);
  f->at = -1;
}

/* the next frame; false at the end */
static bool film_step(struct film *f) {
  for (;;) {
    int r = avcodec_receive_frame(f->codec, f->frame);
    if (r == 0) {
      f->at++;
      return true;
    }
    if (r != AVERROR(EAGAIN))
      return false;
    if ((r = av_read_frame(f->in, f->packet)) < 0)
      avcodec_send_packet(f->codec, NULL);
    else {
      if (f->packet->stream_index == f->stream)
        avcodec_send_packet(f->codec, f->packet);
      av_packet_unref(f->packet);
    }
  }
}

/* a wallpaper surface */
struct pane {
  struct wl_surface *surface;
  struct zwlr_layer_surface_v1 *layer;
  struct wl_egl_window *window;
  struct wp_viewport
      *view; /* the picture has the screen's pixels, whatever the scale */
  struct wl_callback *callback;
  EGLSurface egl;
  int width, height, scale;
  bool ready, wants; /* the compositor asked for a frame */
};

static struct wl_display *display;
static struct wl_compositor *compositor;
static struct wl_output *output;
static struct zwlr_layer_shell_v1 *shell;
static struct wp_viewporter *viewporter;
static int output_scale = 1, output_width, output_height;
static EGLDisplay egl;
static EGLConfig config;
static EGLContext context;
static volatile sig_atomic_t reread;

static void on_frame(void *data, struct wl_callback *c, uint32_t t) {
  struct pane *p = data;
  (void)t;
  wl_callback_destroy(c);
  p->callback = NULL;
  p->wants = true;
}
static const struct wl_callback_listener frame_listener = {on_frame};

static void ask(struct pane *p) {
  if (p->callback)
    return;
  p->callback = wl_surface_frame(p->surface);
  wl_callback_add_listener(p->callback, &frame_listener, p);
}

static void on_configure(void *data, struct zwlr_layer_surface_v1 *l,
                         uint32_t serial, uint32_t w, uint32_t h) {
  struct pane *p = data;
  zwlr_layer_surface_v1_ack_configure(l, serial);
  if (w && h)
    wp_viewport_set_destination(p->view, w, h);
  int width = (output_width ? output_width : (int)w * p->scale),
      height = (output_height ? output_height : (int)h * p->scale);
  if (!w || !h || (p->window && width == p->width && height == p->height)) {
    p->ready = p->window != NULL;
    return;
  }
  p->width = width;
  p->height = height;
  wl_surface_set_buffer_scale(p->surface, 1);
  if (p->window)
    wl_egl_window_resize(p->window, width, height, 0, 0);
  else {
    p->window = wl_egl_window_create(p->surface, width, height);
    p->egl = eglCreateWindowSurface(egl, config, (EGLNativeWindowType)p->window,
                                    NULL);
    if (p->egl == EGL_NO_SURFACE)
      die("no drawing surface");
  }
  p->ready = p->wants = true;
}
static void on_closed(void *data, struct zwlr_layer_surface_v1 *l) {
  (void)data;
  (void)l;
  exit(0);
}
static const struct zwlr_layer_surface_v1_listener layer_listener = {
    on_configure, on_closed};

static void mode(void *d, struct wl_output *o, uint32_t flags, int32_t w,
                 int32_t h, int32_t r) {
  (void)d;
  (void)o;
  (void)r;
  if (flags & WL_OUTPUT_MODE_CURRENT) {
    output_width = w;
    output_height = h;
  }
}
static void geometry(void *d, struct wl_output *o, int32_t x, int32_t y,
                     int32_t w, int32_t h, int32_t s, const char *a,
                     const char *b, int32_t t) {
  (void)d;
  (void)o;
  (void)x;
  (void)y;
  (void)w;
  (void)h;
  (void)s;
  (void)a;
  (void)b;
  (void)t;
}
static void done(void *d, struct wl_output *o) {
  (void)d;
  (void)o;
}
static void scale(void *d, struct wl_output *o, int32_t s) {
  (void)d;
  (void)o;
  output_scale = s;
}
static const struct wl_output_listener output_listener = {geometry, mode, done,
                                                          scale,    NULL, NULL};

static void on_global(void *d, struct wl_registry *r, uint32_t name,
                      const char *what, uint32_t version) {
  (void)d;
  (void)version;
  if (!strcmp(what, wl_compositor_interface.name))
    compositor = wl_registry_bind(r, name, &wl_compositor_interface, 4);
  else if (!strcmp(what, zwlr_layer_shell_v1_interface.name))
    shell = wl_registry_bind(r, name, &zwlr_layer_shell_v1_interface, 1);
  else if (!strcmp(what, wp_viewporter_interface.name))
    viewporter = wl_registry_bind(r, name, &wp_viewporter_interface, 1);
  else if (!strcmp(what, wl_output_interface.name) && !output) {
    output = wl_registry_bind(r, name, &wl_output_interface, 2);
    wl_output_add_listener(output, &output_listener, NULL);
  }
}
static void on_gone(void *d, struct wl_registry *r, uint32_t name) {
  (void)d;
  (void)r;
  (void)name;
}
static const struct wl_registry_listener registry_listener = {on_global,
                                                              on_gone};

static void pane_open(struct pane *p, const char *name, bool opaque) {
  p->scale = output_scale;
  p->surface = wl_compositor_create_surface(compositor);
  p->view = wp_viewporter_get_viewport(viewporter, p->surface);
  p->layer = zwlr_layer_shell_v1_get_layer_surface(
      shell, p->surface, output, ZWLR_LAYER_SHELL_V1_LAYER_BACKGROUND, name);
  zwlr_layer_surface_v1_set_anchor(p->layer, 15);
  zwlr_layer_surface_v1_set_exclusive_zone(p->layer, -1);
  zwlr_layer_surface_v1_add_listener(p->layer, &layer_listener, p);
  struct wl_region *none = wl_compositor_create_region(compositor);
  wl_surface_set_input_region(p->surface, none);
  if (opaque)
    wl_region_add(none, 0, 0, INT32_MAX, INT32_MAX),
        wl_surface_set_opaque_region(p->surface, none);
  wl_region_destroy(none);
  wl_surface_commit(p->surface);
}

static void pane_close(struct pane *p) {
  if (!p->surface)
    return;
  if (p->callback)
    wl_callback_destroy(p->callback);
  eglMakeCurrent(egl, EGL_NO_SURFACE, EGL_NO_SURFACE, context);
  if (p->window) {
    eglDestroySurface(egl, p->egl);
    wl_egl_window_destroy(p->window);
  }
  wp_viewport_destroy(p->view);
  zwlr_layer_surface_v1_destroy(p->layer);
  wl_surface_destroy(p->surface);
  *p = (struct pane){0};
}

static const char *vertex =
    "attribute vec2 at; varying vec2 uv; uniform vec2 cover;"
    "void main() { uv = (at * vec2(.5, -.5)) * cover + .5; gl_Position = "
    "vec4(at, 0., 1.); }";
/* BT.709, limited range, which is what the importer writes */
static const char *fragment =
    "precision highp float; varying vec2 uv; uniform sampler2D y, u, v, mask; "
    "uniform float cut, dim;"
    "void main() {"
    " vec3 c = vec3(texture2D(y, uv).r - .0627, texture2D(u, uv).r - .502, "
    "texture2D(v, uv).r - .502);"
    " vec3 rgb = clamp(vec3(1.1644 * c.x + 1.7927 * c.z, 1.1644 * c.x - .2132 "
    "* c.y - .5329 * c.z, 1.1644 * c.x + 2.1124 * c.y), 0., 1.);"
    " float a = cut > .5 ? smoothstep(.12, .88, (texture2D(mask, uv).r - "
    ".0627) * 1.1644) : 1.;"
    " gl_FragColor = vec4(rgb * a * (1. - dim * cut), a); }";

static GLuint compile(GLenum kind, const char *source) {
  GLuint s = glCreateShader(kind);
  GLint ok;
  glShaderSource(s, 1, &source, NULL);
  glCompileShader(s);
  glGetShaderiv(s, GL_COMPILE_STATUS, &ok);
  if (!ok) {
    char log[500];
    glGetShaderInfoLog(s, sizeof log, NULL, log);
    die(log);
  }
  return s;
}

#ifndef GL_UNPACK_ROW_LENGTH
#define GL_UNPACK_ROW_LENGTH 0x0CF2
#endif

static void upload(int unit, GLuint texture, const uint8_t *data, int stride,
                   int w, int h, int have[2]) {
  glActiveTexture(GL_TEXTURE0 + unit);
  glBindTexture(GL_TEXTURE_2D, texture);
  glPixelStorei(GL_UNPACK_ROW_LENGTH, stride);
  if (have[0] == w && have[1] == h)
    glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, w, h, GL_LUMINANCE,
                    GL_UNSIGNED_BYTE, data);
  else {
    glTexImage2D(GL_TEXTURE_2D, 0, GL_LUMINANCE, w, h, 0, GL_LUMINANCE,
                 GL_UNSIGNED_BYTE, data);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    have[0] = w;
    have[1] = h;
  }
}

static void on_hup(int s) {
  (void)s;
  reread = 1;
}

int main(int argc, char **argv) {
  if (argc < 2 || argc > 4)
    die("theme_live_player VIDEO [MASK [DIM]]");
  av_log_set_level(AV_LOG_ERROR);
  struct film film, mask;
  if (!film_open(&film, argv[1], 2))
    die("cannot play this video");
  bool cut = argc > 2 && film_open(&mask, argv[2], 1);
  double period = 1 / (film.rate > 1 && film.rate <= 60 ? film.rate : 30);

  if (!(display = wl_display_connect(NULL)))
    die("no desktop");
  struct wl_registry *registry = wl_display_get_registry(display);
  wl_registry_add_listener(registry, &registry_listener, NULL);
  wl_display_roundtrip(display);
  wl_display_roundtrip(display);
  if (!compositor || !shell || !viewporter || !output)
    die("this desktop takes no wallpaper program");

  egl = eglGetDisplay((EGLNativeDisplayType)display);
  EGLint n;
  const EGLint want[] = {EGL_SURFACE_TYPE,
                         EGL_WINDOW_BIT,
                         EGL_RENDERABLE_TYPE,
                         EGL_OPENGL_ES2_BIT,
                         EGL_RED_SIZE,
                         8,
                         EGL_GREEN_SIZE,
                         8,
                         EGL_BLUE_SIZE,
                         8,
                         EGL_ALPHA_SIZE,
                         8,
                         EGL_NONE};
  const EGLint version[] = {EGL_CONTEXT_CLIENT_VERSION, 3, EGL_NONE};
  if (!eglInitialize(egl, NULL, NULL) || !eglBindAPI(EGL_OPENGL_ES_API) ||
      !eglChooseConfig(egl, want, &config, 1, &n) || !n)
    die("no OpenGL");
  if ((context = eglCreateContext(egl, config, EGL_NO_CONTEXT, version)) ==
      EGL_NO_CONTEXT)
    die("no OpenGL context");

  struct pane back = {0}, front = {0};
  pane_open(&back, "theme-live-wallpaper", true);
  if (cut)
    pane_open(&front, "theme-wallpaper-subject", false);
  while (!back.ready || (cut && !front.ready))
    if (wl_display_dispatch(display) < 0)
      die("the desktop went away");
  eglMakeCurrent(egl, back.egl, back.egl, context);
  fprintf(stderr, "theme_live_player: %s, %dx%d, %.2f fps%s\n",
          (const char *)glGetString(GL_RENDERER), back.width, back.height,
          1 / period, cut ? ", with subject" : "");

  GLuint program = glCreateProgram(), textures[4];
  int have[4][2] = {{0}};
  glAttachShader(program, compile(GL_VERTEX_SHADER, vertex));
  glAttachShader(program, compile(GL_FRAGMENT_SHADER, fragment));
  glBindAttribLocation(program, 0, "at");
  glLinkProgram(program);
  glUseProgram(program);
  const char *names[] = {"y", "u", "v", "mask"};
  for (int i = 0; i < 4; i++)
    glUniform1i(glGetUniformLocation(program, names[i]), i);
  GLint u_cut = glGetUniformLocation(program, "cut"),
        u_cover = glGetUniformLocation(program, "cover");
  glUniform1f(glGetUniformLocation(program, "dim"),
              argc > 3 ? atof(argv[3]) : 0);
  glGenTextures(4, textures);
  glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
  static const GLfloat quad[] = {-1, -1, 1, -1, -1, 1, 1, 1};
  glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 0, quad);
  glEnableVertexAttribArray(0);

  signal(SIGHUP, on_hup);
  signal(SIGPIPE, SIG_IGN);
  double due = now();
  for (;;) {
    if (reread) {
      reread = 0;
      if (cut)
        film_close(&mask), pane_close(&front);
      cut = argc > 2 && film_open(&mask, argv[2], 1);
      if (cut) {
        pane_open(&front, "theme-wallpaper-subject", false);
        while (!front.ready)
          if (wl_display_dispatch(display) < 0)
            die("the desktop went away");
      }
    }
    /* Nobody asks for frames while no part of the wallpaper is seen, and then
     * nothing is decoded. */
    bool wanted = back.wants || (cut && front.wants);
    double wait = wanted ? due - now() : 1;
    if (wait > 0) {
      while (wl_display_prepare_read(display))
        wl_display_dispatch_pending(display);
      wl_display_flush(display);
      struct pollfd fd = {wl_display_get_fd(display), POLLIN, 0};
      if (poll(&fd, 1, (int)(wait * 1000) + 1) > 0) {
        if (wl_display_read_events(display) < 0)
          die("the desktop went away");
      } else
        wl_display_cancel_read(display);
      if (wl_display_dispatch_pending(display) < 0)
        die("the desktop went away");
      continue;
    }
    if (!film_step(&film)) {
      film_rewind(&film);
      if (!film_step(&film))
        die("the video has no pictures");
    }
    if (cut) {
      if (mask.at >= film.at)
        film_rewind(&mask);
      while (mask.at < film.at && film_step(&mask)) {
      }
    }
    due += period;
    if (due < now() - period)
      due = now();

    AVFrame *f = film.frame;
    if (f->format != AV_PIX_FMT_YUV420P && f->format != AV_PIX_FMT_YUVJ420P)
      die("the video has to be 4:2:0");
    for (int i = 0; i < 3; i++)
      upload(i, textures[i], f->data[i], f->linesize[i],
             i ? (f->width + 1) / 2 : f->width,
             i ? (f->height + 1) / 2 : f->height, have[i]);
    if (cut && mask.at >= 0)
      upload(3, textures[3], mask.frame->data[0], mask.frame->linesize[0],
             mask.frame->width, mask.frame->height, have[3]);
    for (int i = 0; i < (cut ? 2 : 1); i++) {
      struct pane *p = i ? &front : &back;
      /* the subject is hidden most of the time; its first frame after that is
       * the right one */
      if (i && !p->wants)
        continue;
      eglMakeCurrent(egl, p->egl, p->egl, context);
      eglSwapInterval(egl, 0);
      glViewport(0, 0, p->width, p->height);
      float video = (float)f->width / f->height,
            screen = (float)p->width / p->height;
      glUniform2f(u_cover, video > screen ? screen / video : 1,
                  video > screen ? 1 : video / screen);
      glUniform1f(u_cut, i);
      if (i)
        glClearColor(0, 0, 0, 0), glClear(GL_COLOR_BUFFER_BIT);
      glDrawArrays(GL_TRIANGLE_STRIP, 0, 4);
      p->wants = false;
      ask(p);
      eglSwapBuffers(egl, p->egl);
    }
  }
}
