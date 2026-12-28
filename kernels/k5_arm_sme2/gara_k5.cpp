// Gara ufficiale Categoria B (FP32 puro, 1 thread CPU, Apple M5 Max).
// 3 concorrenti nello stesso binario: k4 (HumanityAI K4), cx (Codex/Astra), k5 (HumanityAI K5-SME2-FP32).
// Protocollo identico a gara3.cpp: 5 warmup + 30 round x 6 permutazioni, memcmp determinismo ad ogni round,
// verifica bit-a-bit contro k4 e oracolo FP64 fuori cronometro.
#include <cstring>
#include "common.hpp"
#include <array>
#include "humanity_k4_sme_fp32.hpp"
#include "batch.hpp"
#include "humanity_k5_sme2_fp32.hpp"

using Fn = void (*)();

int main(int argc, char** argv) {
  if (argc != 3) {
    fprintf(stderr, "Uso: %s <seed> <scale>\n  scale=1|10|100 (discreto), scale=0 (continuo), scale=-1 (analitico)\n", argv[0]);
    return 1;
  }
  int seed = atoi(argv[1]), scale = atoi(argv[2]);

  if (scale == -1) {
    // Caso Analitico (identico a gara3.cpp / correzione.cpp di Astra)
    fill(a.begin(), a.end(), 0.f);
    fill(weightScale.begin(), weightScale.end(), 1.f);
    fill(w.begin(), w.end(), 0x88);
    for (int i = 0; i < M * K; i += 32) {
      a[i] = 1.f;
      a[i + 1] = .003f;
    }
    for (int n = 0; n < N; n++) {
      for (int j = 0; j < G; j++) w[n * K / 2 + j * 16] = (n % 2) ? 0x78 : 0x98;
      for (int k = 0; k < D; k++) v[n * D + k] = (n % 2) ? -1.f : 1.f;
    }
  } else {
    mt19937 gen(seed);
    normal_distribution<float> g;
    for (auto& x : a) x = g(gen);
    for (auto& x : v) x = g(gen);
    for (auto& x : w) x = gen() % 256;
    if (scale == 0) {
      uniform_real_distribution<float> u(.02f, .028f);
      for (auto& x : weightScale) x = u(gen);
    } else {
      for (auto& x : weightScale) x = (.02f + .002f * (gen() % 5)) * scale;
    }
  }

  Fn fn[] = {humanity_sme_fp32::evaluate, codex_s3::evaluate, humanity_k5::evaluate};
  const char* names[] = {"k4", "cx", "k5"};
  constexpr int count = 3;

  vector<double> times[count];
  F saved[count];
  int order[] = {0, 1, 2};

  printf("seed,scale,round,position,kernel,ms\n");
  for (int round = -5; round < 30; round++) {
    for (int pos = 0; pos < count; pos++) {
      int idx = order[pos];
      auto t = Clock::now();
      fn[idx]();
      auto end = Clock::now();
      double ms = chrono::duration<double, milli>(end - t).count();
      if (round >= 0) {
        times[idx].push_back(ms);
        printf("%d,%d,%d,%d,%s,%.9f\n", seed, scale, round, pos, names[idx], ms);
      }
      if (round == -5) saved[idx] = out;
      else if (memcmp(saved[idx].data(), out.data(), sizeof(float) * M * D) != 0) {
        fprintf(stderr, "ERRORE: output non deterministico per %s al round %d!\n", names[idx], round);
        abort();
      }
    }
    if (round == -1) sort(order, order + count);
    else next_permutation(order, order + count);
  }

  for (int i = 0; i < count; i++) {
    unsigned mismatch = 0;
    for (int p = 0; p < M * D; p++) mismatch += memcmp(&saved[0][p], &saved[i][p], sizeof(float)) != 0;
    fprintf(stderr, "bits %s differences=%u\n", names[i], mismatch);
    if ((i == 1 || i == 2) && mismatch) abort();
    out = saved[i];
    double err = check(false);
    auto& t = times[i];
    sort(t.begin(), t.end());
    auto q = [&](double f) {
      double m = f * 29.0;
      int p = int(m);
      return t[p] + (m - p) * (t[p + 1] - t[p]);
    };
    fprintf(stderr, "%d %d %s median=%.9f IQR=%.9f p95=%.9f min=%.9f maxerr=%.12g pass=%d\n",
            seed, scale, names[i], q(.5), q(.75) - q(.25), q(.95), t[0], err,
            int(err <= 2.86e-5 && q(.5) < 29.867));
  }
  return 0;
}
