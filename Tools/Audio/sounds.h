/* Ses işlevleri. Her biri boş bir kanala yazar; v = çeşit numarası (1, 2, 3...). */
#ifndef SOUNDS_H
#define SOUNDS_H
#include "syn_core.h"
#define SND(n) void n(Bus *b, Rng *g, int v)
/* syn_fx.c: mutfak, kapı, adım, eşya */
SND(fx_step_concrete); SND(fx_step_wood); SND(fx_step_wet); SND(fx_ball_bounce); SND(fx_ball_rim); SND(fx_ball_net); SND(fx_door_slide_open); SND(fx_door_slide_close); SND(fx_door_chime);
SND(fx_lavash_place); SND(fx_kofte_squish); SND(fx_kofte_spread); SND(fx_lettuce_drop); SND(fx_parsley_sprinkle); SND(fx_lemon_squeeze);
SND(fx_sauce_pour); SND(fx_pickle_drop); SND(fx_wrap_roll); SND(fx_paper_wrap); SND(fx_plate_set); SND(fx_knife_chop); SND(fx_fridge_open);
SND(fx_fridge_close); SND(fx_bottle_clink); SND(fx_pour_drink); SND(fx_tea_stir); SND(fx_sink_water); SND(fx_register_ding); SND(fx_cash_drawer);
SND(fx_coins); SND(fx_bell); SND(fx_vending_buy); SND(fx_bicycle_bell); SND(fx_thunder); SND(fx_phone_ring); SND(fx_eat); SND(fx_sip); SND(fx_train_pass); SND(fx_crossing_bell); SND(fx_cat_purr); SND(fx_car_horn); SND(fx_engine); SND(fx_crash); SND(fx_skid); SND(fx_car_door);
/* syn_ambience.c: dikişsiz ortam döngüleri */
SND(am_street_day); SND(am_street_night); SND(am_rain_light); SND(am_rain_heavy); SND(am_wind); SND(am_birds); SND(am_cicadas); SND(am_shop_tone); SND(am_murmur); SND(am_kitchen); SND(am_fridge);
/* syn_voice.c: biçimlendiricili (formant) ses */
SND(vo_happy_f); SND(vo_happy_m); SND(vo_neutral_f); SND(vo_neutral_m); SND(vo_angry_f); SND(vo_angry_m); SND(vo_cheer); SND(vo_cat_meow);
void babble(Bus *b, double t, double dur, double f0, double tract, double gain, double p, Rng *g);   /* kalabalık uğultusu için tek konuşmacı */
/* syn_music.c: çalgılar ve besteler */
SND(mu_day); SND(mu_evening); SND(mu_menu); SND(mu_station_chime); SND(mu_ui_click); SND(mu_ui_open); SND(mu_ui_close); SND(mu_ui_error); SND(mu_ui_success); SND(mu_level_up); SND(mu_day_start); SND(mu_day_end); SND(mu_rain); SND(mu_busy); SND(mu_day_end_theme); SND(mu_test);
/* syn_busk.c: sokak müzisyenleri, bar, rulet, fare yarışı */
SND(mu_busk_guitar); SND(mu_busk_violin); SND(mu_busk_shamisen); SND(mu_busk_duo); SND(mu_bar); SND(mu_win); SND(fx_roulette); SND(fx_chip); SND(fx_mice); SND(fx_race_bell);
void tone_bell(Bus *b, double t, double f, double gain, double t60, double p);
/* döngülü gürültü yatağı: süzgeç zinciri, şiddet dalgası (derinlik, Hz), stereo genişliği */
typedef struct { int type; double f, q, g; } Eq;
void bed(Bus *b, const Eq *e, int ne, double gain, double am_depth, double am_rate, double width, Rng *g);
/* ortak cisimler */
extern const Mode WOODF[6], BOARD[5], CERAMIC[7], GLASS[5], TEAG[4], COIN[5], CAN[5], PANE[5];
#endif
