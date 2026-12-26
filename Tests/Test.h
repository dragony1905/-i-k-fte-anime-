#pragma once
// Bağımlılıksız küçük test çatısı. TEST(grup, ad) { CHECK(...); }
#include <cmath>
#include <cstdio>
#include <functional>
#include <string>
#include <vector>

struct FTestCase { const char* Group; const char* Name; std::function<void()> Fn; };
std::vector<FTestCase>& AllTests();
extern int GFailures;
extern int GChecks;
struct FTestReg { FTestReg(const char* G, const char* N, std::function<void()> F) { AllTests().push_back({G, N, std::move(F)}); } };

#define TEST(G, N) static void G##_##N(); static FTestReg Reg_##G##_##N(#G, #N, G##_##N); static void G##_##N()
#define CHECK(C) do { ++GChecks; if (!(C)) { ++GFailures; std::printf("    BAŞARISIZ %s:%d  %s\n", __FILE__, __LINE__, #C); } } while (0)
#define CHECK_NEAR(A, B, E) do { ++GChecks; const double a_ = (A), b_ = (B); if (!(std::fabs(a_ - b_) <= (E))) { ++GFailures; std::printf("    BAŞARISIZ %s:%d  %s = %g, beklenen %s = %g (±%g)\n", __FILE__, __LINE__, #A, a_, #B, b_, double(E)); } } while (0)
#define CHECK_MSG(C, ...) do { ++GChecks; if (!(C)) { ++GFailures; std::printf("    BAŞARISIZ %s:%d  %s  ", __FILE__, __LINE__, #C); std::printf(__VA_ARGS__); std::printf("\n"); } } while (0)
