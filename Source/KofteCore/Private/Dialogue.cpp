#include "Kofte/Dialogue.h"
#include "Kofte/GameSim.h"
#include <algorithm>
#include <bit>

namespace Kofte
{
namespace
{
// kim
constexpr uint32_t Bit(EArchetype T) { return 1u << Idx(T); }
constexpr uint32_t Om = Bit(EArchetype::OfficeMan), Ow = Bit(EArchetype::OfficeWoman), Sg = Bit(EArchetype::StudentGirl), Sb = Bit(EArchetype::StudentBoy), Gm = Bit(EArchetype::Grandma), Gp = Bit(EArchetype::Grandpa),
	At = Bit(EArchetype::Athlete), Tr = Bit(EArchetype::TouristTR), Mu = Bit(EArchetype::Musician), Mo = Bit(EArchetype::Mother);
constexpr uint32_t Of = Om | Ow, St = Sg | Sb, El = Gm | Gp, All = 0;
// ne zaman: yazılan koşulların hepsi tutmalı
enum : uint32_t
{
	Rain = 1u << 0, Clear = 1u << 1, Morning = 1u << 2, Noon = 1u << 3, Evening = 1u << 4, Late = 1u << 5, Weekend = 1u << 6,
	New = 1u << 7, Pal = 1u << 8, Dear = 1u << 9,                                     // yabancı; arkadaş ve üstü; dost
	Working = 1u << 10, InPark = 1u << 11, AtTemple = 1u << 12, Shopping = 1u << 13, Seated = 1u << 14,
	Cheerful = 1u << 15, Calm = 1u << 16, Tired = 1u << 17, Grumpy = 1u << 18, Dreamy = 1u << 19,
	Chatty = 1u << 20, Quiet = 1u << 21,
	Came = 1u << 22, Upset = 1u << 23, Fan = 1u << 24, Never = 1u << 25,              // dükkânla geçmişi
	Gifted = 1u << 26, Helped = 1u << 27, Missed = 1u << 28, HasPal = 1u << 29, ShopOn = 1u << 30
};
constexpr uint32_t Hob(EHobby H) { return 1u << Idx(H); }

struct FLine { const char* Text; uint32_t Who = All; uint32_t When = 0; uint32_t Hobby = 0; };

constexpr FLine Greets[] = {
	{"Merhaba."}, {"Selam, nasılsınız?", All, New}, {"İyi günler. Mahalleye hoş geldiniz.", All, New}, {"Siz yeni dükkânın sahibi değil misiniz?", All, New}, {"Merhaba, galiba daha önce karşılaşmadık.", All, New},
	{"Günaydın. Erkencisiniz.", All, New | Morning}, {"Günaydın! Dükkândan yine güzel kokular geliyor.", All, Morning | ShopOn}, {"Günaydın! Çayı koydun mu?", All, Morning | Pal}, {"Günaydın... Daha gözüm açılmadı.", All, Morning | Tired},
	{"Merhaba! İşler nasıl gidiyor?"}, {"Kolay gelsin!", All, ShopOn}, {"Merhaba. Öğle kalabalığı dindi mi?", All, Noon | ShopOn}, {"Selam! Karnım zil çalıyor, iyi denk geldin.", All, Noon},
	{"İyi akşamlar."}, {"İyi akşamlar! Bugün de çok çalıştın.", All, Evening | Pal}, {"İyi akşamlar. Işıkların yanınca sokak güzelleşiyor.", All, Evening}, {"Bu saatte sen de mi ayaktasın?", All, Late}, {"İyi geceler demeye az kaldı ama merhaba.", All, Late},
	{"Merhaba! Şemsiyen yok mu, ıslanacaksın.", All, Rain}, {"Merhaba. Bu yağmurda dışarıda kalmayın.", All, Rain | New}, {"Selam! Saçak altına gel, konuşalım.", All, Rain | Pal}, {"Merhaba! Hava ne güzel, değil mi?", All, Clear},
	{"Ooo, tam da seni düşünüyordum!", All, Dear}, {"Gel bakalım, yüzünü gördüm ya keyfim yerine geldi.", All, Dear}, {"İşte benim en sevdiğim komşu.", All, Dear | Cheerful}, {"Selam! Seni görmek iyi oldu.", All, Pal}, {"Hey, buradayım!", St | Mu | At, Pal},
	{"Nerelerdeydin? Kaç gündür yoksun.", All, Missed | Pal}, {"Uzun zaman oldu, bir şey mi vardı?", All, Missed}, {"Merhaba. Geçen seferden beri görüşemedik.", All, Missed},
	{"Merhaba evlat. Dur, gözlüğümü takayım. Hah, şimdi tanıdım.", El}, {"Hoş geldin evladım.", El, Pal}, {"Merhaba kızım, üşütme kendini.", El, Rain}, {"Selam kızım. Annene benzettim seni bir an.", Gm, Pal},
	{"Selamünaleyküm hemşehrim! Türkçe duymak ne güzel.", Tr}, {"Oo, hemşehrim! Ne var ne yok?", Tr, Pal}, {"Merhaba canım, buralarda Türkçe konuşan bulmak ne nimet.", Tr, New},
	{"Selam! Dersten kaçmadım, öğle arası.", St, Noon}, {"Merhaba abla!", St, Pal}, {"Merhaba... Pardon, kulaklık takılıydı.", St | Mu}, {"Selam! Dur, nefesim bir yerine gelsin.", At}, {"Merhaba! Koşuya katılmak ister misin?", At, Pal},
	{"Merhaba. Yarım dakikam var, tren kaçmasın.", Of, Morning}, {"Merhaba. Bugün dördüncü kahvem bu.", Of, Tired}, {"Merhaba, sessiz konuşalım, küçük yeni uyudu.", Mo}, {"Selam! Kucağım dolu, el sallayamıyorum.", Mo, Shopping},
	{"Merhaba. Bugün pek havamda değilim ama buyur.", All, Grumpy}, {"Selam! Bugün her şey yolunda gidiyor.", All, Cheerful}, {"Ha? Merhaba! Dalmışım.", All, Dreamy}, {"...Merhaba.", All, Quiet | New}, {"Merhabalar, merhabalar! Anlat bakalım!", All, Chatty},
	{"Merhaba! Verdiğin {hediye} hâlâ aklımda.", All, Gifted}, {"Gel gel, sana bir teşekkür borcum vardı.", All, Helped},
};

constexpr FLine Chats[] = {
	// herkes
	{"Mahalle sen geldiğinden beri daha canlı.", All, Pal}, {"Seninle konuşmak iyi geliyor, biliyor musun?", All, Pal}, {"Bir gün tarifini öğretir misin? Söz, kimseye söylemem.", All, Pal | Came}, {"Dün rüyamda dürüm sarıyordum. Seninkiler kadar sıkı olmadı.", All, Pal | Dreamy},
	{"Bazen bu sokakta hiç acele etmeden yürüyorum. İnsan neler fark ediyor.", All, Calm}, {"Kaldırımdaki çiçekleri kim suluyor, merak ediyorum. Her sabah ıslaklar.", All, Morning}, {"Akşamları fenerler yanınca fotoğraf gibi oluyor burası.", All, Evening},
	{"Bu saatte sokağın sesi bile değişiyor. Yalnız uzaktaki tren kalıyor.", All, Late}, {"Hafta sonu hiçbir şey yapmamaya niyetliyim. Bakalım başarabilecek miyim.", All, Weekend}, {"Hafta sonu kalabalığı sana yaramıştır.", All, Weekend | ShopOn},
	{"Yağmurlu günde sıcak çay gibisi yok. Sen de yapıyormuşsun.", All, Rain}, {"Çamaşırlar yine dışarıda kaldı. Hava durumuna güvenilmiyor.", All, Rain}, {"Yağmurun tenteye vuruşunu seviyorum. İnsanın içi yavaşlıyor.", All, Rain | Calm}, {"Ayakkabımın içi göl oldu. Bir de gülümse diyorlar.", All, Rain | Grumpy},
	{"Böyle havada eve kapanmak ayıp.", All, Clear}, {"Güneş çıkınca herkes birden parka iniyor, fark ettin mi?", All, Clear | InPark}, {"Gölgede yer buldun mu, bırakma derim.", All, Clear | Seated},
	{"Parkta oturup hiçbir şey düşünmemek de bir iş.", All, InPark}, {"Şu bankı seviyorum. Bütün mahalle önümden geçiyor.", All, Seated}, {"Bugün dilek tuttum. Söylersem olmazmış, sorma.", All, AtTemple}, {"Burada insan ister istemez sesini alçaltıyor.", All, AtTemple},
	{"Alışveriş listesini evde unuttum. Aklımda yalnız süt kaldı.", All, Shopping}, {"Market kalabalık. En yavaş sıraya ben girdim, her zamanki gibi.", All, Shopping},
	// ruh hâli
	{"Bugün sabahtan beri gülümsüyorum, sebebini ben de bilmiyorum.", All, Cheerful}, {"Yolda bozuk para buldum. Gün böyle başlarsa iyi gider.", All, Cheerful | Morning}, {"Sana bir fıkra anlatırdım ama yarısında kendim gülüyorum.", All, Cheerful | Chatty},
	{"Gece iyi uyuyamadım. Cümlelerim yarım kalırsa kusura bakma.", All, Tired}, {"Bugün merdivenler her zamankinden uzun geldi.", All, Tired}, {"Erken yatacağım diyorum, sonra saat bir oluyor.", All, Tired | Evening},
	{"Komşunun matkabı sabah yedide başladı. Gerisini sen düşün.", All, Grumpy}, {"Bugün herkes üstüme üstüme geliyor. Sen hariç.", All, Grumpy | Pal}, {"Kapıyı anahtarla içeride unuttum. Çilingir bekliyorum.", All, Grumpy},
	{"Bulutlar bugün balığa benziyor. Şuradaki bayağı uskumru.", All, Dreamy}, {"Bir gün trene binip son durağa kadar gideceğim. Sebepsiz.", All, Dreamy}, {"Küçük bir defterim var, aklıma gelen güzel kelimeleri yazıyorum.", All, Dreamy | Quiet},
	{"Pek konuşkan değilimdir. Ama dinlemeyi severim.", All, Quiet}, {"Kalabalıkta yoruluyorum. Senin dükkânın sessiz saatleri hangisi?", All, Quiet | Came}, {"Dur, daha anlatacaklarım bitmedi! Nerede kalmıştım?", All, Chatty},
	{"Duydun mu? Kedi Aralığı'ndaki üç renkli kedi yine birinin kucağında uyumuş.", All, Chatty}, {"Ben konuşmaya başlayınca zaman duruyor sanıyorum. Karşımdaki aynı fikirde olmuyor.", All, Chatty | Pal},
	// dükkân ve geçmiş
	{"Dükkânının önünden geçerken camdan bakıyorum. Köfteyi elinle mi yoğuruyorsun?", All, Never}, {"Çiğ köfte nedir diye sordum, üç kişi üç ayrı şey söyledi.", Of | El | St | Mo | Mu | At, Never}, {"Bir gün cesaretimi toplayıp acılısından isteyeceğim.", All, Never},
	{"{favori} hâlâ aklımda. Bu hafta yine uğrarım.", All, Came}, {"Eve götürdüm, bir ısırık isteyen herkes yarısını yedi.", All, Came}, {"Dürümü iki elle tutmayı öğrendim, artık üstüme dökülmüyor.", All, Came}, {"Nar ekşisini ilk kez sende tattım. Şimdi salataya da koyuyorum.", Of | El | St | Mo | Mu | At, Came},
	{"Misafirim gelince onu önce sana getiriyorum. Turistik yer oldun.", All, Fan}, {"Açık söyleyeyim, senin dürümün bu mahallenin en iyisi.", All, Fan}, {"Arkadaşlar nerede yiyelim deyince artık sormuyorlar, ben söylüyorum.", All, Fan | Chatty},
	{"Geçen sefer biraz kırılmıştım. Ama selamını kesmedin, o da bir şey.", All, Upset}, {"Son gelişimde çok beklemiştim. Bir daha denerim, söz vermiyorum.", All, Upset},
	{"Verdiğin {hediye} masamın üstünde duruyor. Görünce aklıma geliyorsun.", All, Gifted}, {"{hediye} için bir daha teşekkür ederim. Ne zamandır kimse bana hediye almamıştı.", All, Gifted}, {"Geçen günkü yardımını unutmadım. Bir şeye ihtiyacın olursa söyle.", All, Helped},
	{"{arkadas} seni sordu. Selam söyledi.", All, HasPal | Pal}, {"{arkadas} ile dün uzun uzun konuştuk. Konu döndü dolaştı senin dükkâna geldi.", All, HasPal | Came}, {"{arkadas} bana küsmüş galiba. Ne dediğimi bile hatırlamıyorum.", All, HasPal | Grumpy},
	// ofis
	{"Bugün üç toplantı vardı, üçü de bir e-postayla biterdi.", Of}, {"Öğle arası kırk beş dakika. Hızlı servis hayat kurtarıyor.", Of, Noon}, {"Trende ayakta uyumayı öğrendim, gurur mu duysam bilemedim.", Of}, {"Müdür yeni bir program aldı. Eskisini yapan iş şimdi iki kişi istiyor.", Of}, {"Mesai bitti ama telefon bitmedi.", Of, Evening},
	{"Yazıcı yalnız ben acele ederken bozuluyor. Kanıtlayamam ama biliyorum.", Of, Grumpy}, {"Bugün sunumum vardı. Sesim bir kez titredi, kimse fark etmedi sanırım.", Ow}, {"Kravatımı trende taktım, aynasız. Düz mü?", Om, Morning}, {"Terfi konuşuluyor. Dolap değiştirip maaşı aynı bırakmazlarsa iyi.", Of, Pal},
	{"Hafta sonu işe gitmiyorum, ama saat altıda yine uyandım.", Of, Weekend}, {"Masamda küçük bir kaktüs var. Ekipte en az sorun çıkaran o.", Ow}, 
	// öğrenci
	{"Matematik sınavı var. Acı yiyince beyin daha hızlı çalışır mı?", St}, {"Kulüp sonrası hep acıkıyoruz. Beş kişi gelsek masa olur mu?", St}, {"Çiğ köfteyi okulda anlattım, çiğ et sandılar. Bulgurlu olduğunu ben söyledim!", St, Came}, {"Kültür şenliğinde stant kuracağız. Dürüm standı fikrini çalabilir miyiz?", St, Pal},
	{"Ödevi son geceye bıraktım. Yine. Ama bu sefer bitti!", St, Cheerful}, {"Öğretmen trende yanıma oturdu. Hayatımın en uzun iki durağıydı.", St}, {"Sıra arkadaşım senin dürümün resmini defterine çizmiş.", Sg}, {"Saçımı kendim kestim. Dürüst ol, çok mu belli?", Sg, Pal}, {"Bisikletimin zili bozuldu, ağzımla zil sesi çıkarıyorum.", Sb},
	{"Büyüyünce ne olacaksın diye soruyorlar. Daha akşam ne yiyeceğimi bilmiyorum.", St}, {"Bugün okul yok! Uyanınca yarım saat buna sevindim.", St, Weekend}, {"Kütüphanede uyuyakalmışım. Yanağımda kitabın adı çıkmış.", St, Tired},
	// yaşlılar
	{"Bu sokakta elli yıldır otururum. Senin dükkânın yeri eskiden tofucuydu.", El}, {"Tapınağa her sabah uğrarım. Dizler izin verdikçe.", El, Morning}, {"Parktaki kiraz ağacını eşimle biz dikmiştik.", El}, {"Eskiden buraya tramvay gelirdi. Biletçiyle ahbaptım.", Gp}, {"Torunum bana görüntülü arama öğretti. Yarım saat tavanı seyretmiş çocuk.", El},
	{"İlaçlarımı sabah içtim mi içmedim mi, bütün gün onu düşünüyorum.", El, Tired}, {"Hamur açarken bileğin yumuşak olacak. Senin elin yatkın, belli.", Gm}, {"Radyoda gençliğimin şarkısı çaldı. Mutfakta bir tur döndüm, kimse görmedi.", Gm, Cheerful}, {"Shogi'de dün üst üste üç el yendim. Rakibim uyukluyordu ama sayılır.", Gp},
	{"Yağmur gelmeden dizim haber verir. Meteorolojiden iyidir.", El, Rain}, {"Gençler hep koşuyor. Nereye yetişeceklerini ben onlardan iyi biliyorum: bir yere değil.", Gp, Calm}, {"Sana bir kavanoz erik turşusu ayırdım. Kapıdan hatırlat.", Gm, Dear},
	// Türkiyeli
	{"Vallahi memleket kokusu aldım, sokağı şaşırdım.", Tr}, {"Burada isot bulunca ağlayacaktım. Eline sağlık.", Tr}, {"Annem telefonda sordu, orada ne yiyorsun diye. Artık içi rahat.", Tr, Came}, {"İlk geldiğimde çayı şekersiz istedim, yeşil çay getirdiler. Alıştım.", Tr}, {"Burada kimse korna çalmıyor. İlk hafta uyuyamadım sessizlikten.", Tr},
	{"Bayramda topluca sana geliriz. Yer yoksa kapıda yeriz.", Tr, Pal}, {"Balkonda maydanoz yetiştiriyorum. Gurbetin ilacı toprakmış.", Tr}, {"Japonca kursunda yine 'ben köfteyim' demişim. Kimse düzeltmedi.", Tr, Cheerful},
	// müzisyen
	{"Gece bir ezgi geldi aklıma, içinde darbuka var. Senin dükkân yüzünden.", Mu}, {"Parkta çalınca kediler geliyor. En sadık dinleyicilerim.", Mu}, {"Telin biri koptu, şarkıyı beş telle bitirdim. Kimse anlamadı, ben hariç.", Mu}, {"Sokağın sesi la notasında. Dinle bak, tabelalar hep aynı perdeden uğulduyor.", Mu, Dreamy},
	{"Dün altı kişi durup dinledi. Biri gerçekten ağladı, belki soğandandı.", Mu, Cheerful}, {"Provaya geç kaldım ama davulcu daha geç kaldı. Denge önemli.", Mu},
	// sporcu
	{"Sabah iki tur koştum. Kedi Aralığı'nda rekor kırdım.", At, Morning}, {"Protein hesabı yapıyorum. Bulgurda da varmış, öğrendim.", At}, {"Ayakkabılarımın tabanı bitti. Mahalleyi kaç kez dolaştım, sen hesapla.", At}, {"Yokuşu üç kez çıkınca dürümü hak etmiş sayılırım, değil mi?", At, Came},
	{"Yağmurda koşmak ayrı güzel. Kimse yok, yol senin.", At, Rain}, {"Bugün dinlenme günüm. En zor antrenman bu.", At, Calm}, {"Sprint atarken soluğunu say. İçine dört, dışına dört.", At, Pal},
	// anne
	{"Çocuk sebze yemiyor ama dürümün içinde olunca fark etmiyor.", Mo}, {"Salıncak sırası bitmek bilmiyor. Bir nefes alayım dedim.", Mo, InPark}, {"Küçük bugün ilk kez ayakkabısını kendi bağladı. İkisini birbirine, ama olsun.", Mo}, {"Evde en sessiz an, sakız bulduğu an. Ondan korkarım.", Mo}, {"Beş dakika tek başıma yürüdüm. Tatil gibi geldi.", Mo, Tired},
	{"Okul çantasından üç taş, bir kozalak çıktı. Hepsi çok önemliymiş.", Mo, Evening},
	// işindeyken
	{"Mola veriyorum, patron görmesin. Patron benim ama olsun.", All, Working | Cheerful}, {"Bugün iş yoğun. Seni görünce bahane buldum, durdum.", All, Working | Pal}, {"İşe giderken hep aynı taşa basıyorum. Uğur işte.", All, Working | Dreamy},
	// merak konuları
	{"Dün iskelede iki saat bekledim. Balık gelmedi, kafam dinlendi.", All, 0, Hob(EHobby::Fishing)}, {"Oltaya tenekeyle bir de eldiven takıldı. Çifti tamamlayacağım.", All, Cheerful, Hob(EHobby::Fishing)}, {"Yağmurdan sonra balık yüzeye çıkar. Yarın erkenciyim.", All, Rain, Hob(EHobby::Fishing)},
	{"Işık şu an tam fotoğraflık. On dakika sürer, sonra biter.", All, Evening, Hob(EHobby::Photo)}, {"Dükkânının camındaki yansımayı çektim. İçinde sen de varsın.", All, 0, Hob(EHobby::Photo)}, {"Bir kediyi çekmek için yarım saat yere yattım. Kedi sonunda acıdı, döndü.", All, 0, Hob(EHobby::Photo)},
	{"Dünkü maçı izledin mi? Son atışta elimdeki çayı döktüm.", All, 0, Hob(EHobby::Baseball)}, {"Takımım yine sondan ikinci. Ama ikinci!", All, Cheerful, Hob(EHobby::Baseball)}, {"Çocukken sol saha oynardım. Top hep sağa giderdi.", All, 0, Hob(EHobby::Baseball)},
	{"Domatesler bu yıl geç kaldı. Onlarla konuşuyorum, işe yarıyor.", All, 0, Hob(EHobby::Garden)}, {"Saksıya nane ektim, bütün balkonu ele geçirdi.", All, 0, Hob(EHobby::Garden)}, {"Toprak ıslanınca çıkan koku var ya, onu şişelesem zengin olurum.", All, Rain, Hob(EHobby::Garden)},
	{"Yeni cildi bir oturuşta bitirdim. Şimdi altı ay bekleyeceğim.", All, 0, Hob(EHobby::Manga)}, {"Çiğ köfteci bir kahraman olsa hangi gücü olurdu? Bence acıya dayanıklılık.", All, 0, Hob(EHobby::Manga)}, {"Kendi mangamı çiziyorum. Dört sayfadır aynı kapıyı açıyorlar.", All, 0, Hob(EHobby::Manga)},
	{"Evde köfte yoğurmayı denedim. Duvarı da yoğurmuşum.", All, 0, Hob(EHobby::Cooking)}, {"Limonu sıkmadan önce tezgâhta yuvarla. Suyu iki kat çıkar.", All, 0, Hob(EHobby::Cooking)}, {"Dün çorbaya tuz yerine şeker attım. Aile hâlâ konuşmuyor.", All, Grumpy, Hob(EHobby::Cooking)},
	{"Sarman kedi bugün beni görünce kuyruğunu dikti. Günüm güzel geçecek.", All, 0, Hob(EHobby::Cats)}, {"Üç kedinin üçüne de ayrı ad verdim. Hiçbirine bakmıyorlar.", All, 0, Hob(EHobby::Cats)}, {"Cebimde hep mama var. Çamaşır makinesi bundan şikâyetçi.", All, 0, Hob(EHobby::Cats)},
	{"Yirmi dakikada bir tren geçer. Saatimi ona göre ayarlıyorum.", All, 0, Hob(EHobby::Trains)}, {"Sahil treninin sağ tarafına otur, deniz o yanda açılıyor.", All, 0, Hob(EHobby::Trains)}, {"Eski lokomotiflerin sesini taklit edebilirim. Ama burada olmaz.", All, 0, Hob(EHobby::Trains)},
	{"Bin parçalık yapbozda son parça eksik çıktı. Kedi şüpheli.", All, 0, Hob(EHobby::Puzzle)}, {"Bugünkü bulmacada 'acılı yiyecek' sordular. Sekiz harf. Seni düşündüm.", All, 0, Hob(EHobby::Puzzle)}, {"Kuralı basit: önce köşeler, sonra kenarlar, en son gökyüzü.", All, 0, Hob(EHobby::Puzzle)},
	{"Müzik Evi'nde eski bir plak buldum. Cızırtısı bile güzel.", All, 0, Hob(EHobby::Music)}, {"Bir şarkı dilime takıldı, sözlerini bilmiyorum. Bütün gün la la la.", All, 0, Hob(EHobby::Music)}, {"Akşamları sokakta çalanları dinliyorum. Geçen gün ayağımla tempo tutmuşum.", All, Evening, Hob(EHobby::Music)},
};

constexpr FLine Byes[] = {
	{"İyi günler.", All, New}, {"Tanıştığımıza memnun oldum.", All, New}, {"Görüşürüz!"}, {"Hadi kolay gelsin."}, {"Kendine iyi bak, yine konuşalım!", All, Pal}, {"Arayı açma, olur mu?", All, Dear}, {"Yolun açık olsun.", El | Tr}, {"Allah'a emanet ol.", Tr}, {"Islanma, doğru eve!", All, Rain | Pal},
	{"İyi akşamlar, dinlen biraz.", All, Evening}, {"İyi geceler.", All, Late}, {"Ben de kaçayım, tren gelir.", Of | St}, {"Yakında uğrarım, yerimi ayır.", All, Came | Pal}, {"Çocuk beni bekler, hoşça kal.", Mo}, {"Son bir tur daha koşacağım. Görüşürüz!", At}, {"Akşam çalıyorum, yolun düşerse dinle.", Mu, Pal}, {"Hoşça kal evladım.", El},
};

// İki komşunun aralarında konuştuğu: soru, yanıt, söz, karşılık
struct FScene { const char* Say[4]; uint32_t Who = All; uint8_t Need = 0; }; // Need 1: yağmur, 2: dükkâna gelmiş, 3: yağmursuz
constexpr FScene Scenes[] = {
	{{"Akşam ne pişiriyorsun?", "Hiçbir şey, dışarıdan alacağım.", "Çiğ köfteciyi denedin mi?", "Denedim, hâlâ ağzım yanıyor. Bayıldım."}, All, 2},
	{{"Duydun mu, sahil treni yenilenmiş.", "Koltukları mı?", "Yok, anonsu. Daha kibar olmuş.", "Gecikince de kibar mı?"}},
	{{"Şu kedi yine bizim kapıda uyumuş.", "Hangisi, üç renkli mi?", "O. Kira istesem yeridir.", "Mamasını sen veriyorsun, asıl o isteyecek."}},
	{{"Hafta sonu bir planın var mı?", "Uyumak.", "Peki sonra?", "Biraz daha uyumak."}},
	{{"Yağmur ne zaman diner sence?", "Şemsiyemi evde bırakınca yağdı, alınca diner.", "O zaman gidip al.", "Islanırım ama!"}, All, 1},
	{{"Çamaşırı topladın mı?", "Eyvah!", "Koş koş.", "Artık acele etmeye gerek kalmadı."}, All, 1},
	{{"Bugün ne güzel esiyor.", "Parka geçelim mi?", "Çay da alalım.", "Anlaştık."}, All, 3},
	{{"Yeni komşuyla konuştun mu?", "Çiğ köfteci olan mı? Çok kibar.", "Benim adımı hatırladı.", "Benim acı sevmediğimi bile hatırladı."}, All, 2},
	{{"Saçını mı kestirdin?", "Üç gün oldu.", "Ben yeni gördüm.", "Üç gündür seninle konuşuyorum."}},
	{{"Dünkü sınav nasıldı?", "Sorular güzeldi.", "Ya cevaplar?", "Onlar bana uğramadı."}, St},
	{{"Kulüpten sonra dürüme gidelim mi?", "Param yok.", "Ben ısmarlarım.", "Seni hep sevmişimdir."}, St, 2},
	{{"Ödevi yaptın mı?", "Hangi ödevi?", "Yarın teslim olanı.", "Yarın dediğin yarın mı?"}, St},
	{{"Toplantı yine uzadı.", "Bizimki de.", "Bir şey karar verdiniz mi?", "Evet, yeni bir toplantıya."}, Of},
	{{"Trende yer bulabildin mi?", "Bir keresinde, mart ayında.", "Şanslısın.", "Yanlış trene binmişim zaten."}, Of},
	{{"Dizlerin nasıl?", "Hava durumundan iyi biliyor.", "Yarın ne diyor?", "Parçalı ağrılı."}, El},
	{{"Torun büyümüştür.", "Boyu beni geçti, aklı da geçecek.", "Kime çekmiş?", "İyi yanları bana."}, El},
	{{"Eskiden burası tarlaydı.", "Ben de onu diyecektim.", "Dün de demiştin.", "Yarın da derim."}, El},
	{{"Parktaki ağacı budamışlar.", "Kuşlar şaşırmıştır.", "Ben de şaşırdım, gölgem gitmiş.", "Banka şemsiye koyalım."}, All, 3},
	{{"Gece bir ses duydun mu?", "Tren mi?", "Yok, müzik. Bir yerden geliyordu.", "Bu sokakta gizli bir yer var diyorlar."}},
	{{"Bu akşam müzisyenler çalacakmış.", "Hangi köşede?", "Kalabalığı izle, bulursun.", "Yer tutarım sana."}, All, 3},
	{{"Çocuk uyudu mu öğlen?", "Ben uyudum, o oynamış.", "Ev yerinde mi?", "Büyük kısmı."}, Mo},
	{{"Ekmek almaya çıkmıştım.", "Elinde çiçek var.", "Evet, ekmek bitmiş.", "Güzel bahane."}},
	{{"Diyete başladım.", "Ne zaman?", "Yarın.", "O zaman bugün dürüm yiyelim."}, All, 2},
	{{"Telefonum yine doldu.", "Fotoğrafları sil.", "Hepsi kedi, kıyamam.", "Anladım, yeni telefon al."}},
	{{"Kaç kilometre koştun bugün?", "Sekiz. İkisi köpekten kaçarken.", "Onlar da sayılır.", "En hızlı ikisi onlardı."}, At},
	{{"Yeni şarkı nasıl gidiyor?", "Nakaratı bitti.", "Ya gerisi?", "Gerisi için ilham ve kira lazım."}, Mu},
	{{"Hemşehrim, çay var mı evde?", "Olmaz mı, memleketten geldi.", "Akşam geliyorum.", "Simit benden."}, Tr},
	{{"Anahtarımı gördün mü?", "Elinde.", "Ben de onu diyordum.", "Git uyu sen."}},
	{{"Bu mahallede hiçbir şey olmuyor.", "Geçen hafta kedi ağaçta kaldı.", "Doğru, o büyük olaydı.", "İtfaiye bile geldi."}},
	{{"Sence bu renk bana yakıştı mı?", "Yakıştı.", "Bakmadın bile.", "Sana her renk yakışır, ondan."}},
};

bool Fits(const FLine& L, uint32_t Who, uint32_t Hobby, uint32_t Now)
{
	return (L.Who == All || (L.Who & Who) != 0) && (L.Hobby == 0 || (L.Hobby & Hobby) != 0) && (L.When & Now) == L.When;
}
uint32_t Hash(const char* T) // FNV-1a: çizelgeye satır eklense de kayıttaki izler bozulmaz
{
	uint32_t H = 2166136261u;
	for (; *T; ++T) H = (H ^ static_cast<uint8_t>(*T)) * 16777619u;
	return H;
}
uint32_t Mix(uint32_t A, uint32_t B) { uint32_t H = A * 2654435761u ^ (B + 0x9E3779B9u + (A << 6) + (A >> 2)); H ^= H >> 15; H *= 0x85EBCA6Bu; return H ^ (H >> 13); }
std::string Lower(std::string T) // yalnız ilk harf, Türkçe kuralla
{
	static const char* const Pairs[][2] = {{"Ç", "ç"}, {"Ş", "ş"}, {"İ", "i"}, {"Ö", "ö"}, {"Ü", "ü"}, {"I", "ı"}};
	for (const auto& P : Pairs) if (T.rfind(P[0], 0) == 0) return std::string(P[1]) + T.substr(std::char_traits<char>::length(P[0]));
	if (!T.empty() && T[0] >= 'A' && T[0] <= 'Z') T[0] = static_cast<char>(T[0] - 'A' + 'a');
	return T;
}
void Swap(std::string& T, const char* Key, const std::string& To, bool bName = false)
{
	for (size_t P = T.find(Key); P != std::string::npos; P = T.find(Key)) T.replace(P, std::char_traits<char>::length(Key), P == 0 || bName ? To : Lower(To));
}
} // namespace

EDayMood MoodOf(const FResident& R, int32_t Day)
{
	const uint32_t H = Mix(static_cast<uint32_t>(R.Id) + 17u, static_cast<uint32_t>(Day)) % 100u;
	// Sabırsızın aksi günü, konuşkanın neşeli günü daha çoktur
	const uint32_t Bad = static_cast<uint32_t>(6.0f + 18.0f * (1.0f - R.P.Patience)), Good = static_cast<uint32_t>(16.0f + 24.0f * R.P.Chatty);
	return H < Bad ? EDayMood::Grumpy : H < Bad + Good ? EDayMood::Cheerful : H < Bad + Good + 14u ? EDayMood::Tired : H < Bad + Good + 28u ? EDayMood::Dreamy : EDayMood::Calm;
}

EHobby HobbyOf(const FResident& R)
{
	if (R.Type == EArchetype::Musician) return EHobby::Music;
	return static_cast<EHobby>(Mix(static_cast<uint32_t>(R.Id) * 31u + 7u, Hash(R.Name.c_str())) % Idx(EHobby::Count));
}

const char* HobbyTr(EHobby H)
{
	static const char* const N[] = {"balık tutmayı", "fotoğraf çekmeyi", "beyzbol izlemeyi", "bitki yetiştirmeyi", "manga okumayı", "yemek yapmayı", "kedileri beslemeyi", "trenleri seyretmeyi", "bulmaca çözmeyi", "müzik dinlemeyi"};
	return N[Idx(H)];
}

int32_t NumLines(ESay Kind) { return static_cast<int32_t>(Kind == ESay::Greet ? std::size(Greets) : Kind == ESay::Chat ? std::size(Chats) : std::size(Byes)); }
int32_t NumSideTalks() { return static_cast<int32_t>(std::size(Scenes)); }

std::string PlayerLine(ETalk What, EBond Level, uint32_t Seed, const char* GiftTr)
{
	const bool bPal = Idx(Level) >= Idx(EBond::Friend);
	auto Of3 = [Seed](const char* A, const char* B, const char* C) { const char* const L[3] = {A, B, C}; return std::string(L[Seed % 3u]); };
	switch (What)
	{
	case ETalk::Greet: return bPal ? Of3("Selam! Nasılsın?", "Hey, seni gördüğüme sevindim!", "Merhaba, ne var ne yok?") : Of3("Merhaba!", "Merhaba, nasılsınız?", "Selam, kolay gelsin.");
	case ETalk::Chat: return bPal ? Of3("Anlat bakalım, günün nasıl geçiyor?", "Bir solukluk vaktin var mı? Lafla...", "Ne düşünüyorsun öyle?") : Of3("Bugün nasıl gidiyor?", "Biraz konuşalım mı?", "Buralarda neler oluyor?");
	case ETalk::Ask: return Of3("Sana bir şey sorabilir miyim?", "Seni biraz daha tanımak isterim.", "Merak ettim, anlatsana.");
	case ETalk::Invite: return Of3("Dükkâna gelsene, sana özel bir dürüm sarayım.", "Acıktıysan köfte taze, buyur!", "Bugün bize uğrasana.");
	case ETalk::Gift: return std::string("Bunu senin için aldım") + (GiftTr ? std::string(": ") + GiftTr + "." : std::string("."));
	case ETalk::OfferHelp: return Of3("Bir isteğin var mı? Elim boş.", "Yapabileceğim bir şey varsa söyle.", "Yardıma ihtiyacın var mı?");
	case ETalk::GiveFavor: return Of3("İşte, söylediğin şey tamam.", "Ricanı unutmadım, hallettim.", "Sana bir haberim var.");
	case ETalk::AskHelp: return Of3("Senden bir ricam olacak.", "Bana biraz yardım eder misin?", "Dükkânı arkadaşlarına anlatır mısın?");
	default: return bPal ? Of3("Hadi görüşürüz!", "Sonra yine konuşalım.", "Kaçtım ben, kendine iyi bak!") : Of3("İyi günler!", "Hoşça kalın.", "Görüşmek üzere.");
	}
}

std::string SideTalk(const FResident& A, const FResident& B, int32_t Scene, bool bSecond, bool bRain, int32_t Beat)
{
	if (Beat < 0 || Beat > 3 || (Beat % 2 == 1) != bSecond) return {};
	const uint32_t Who = 1u << Idx(A.Type), Other = 1u << Idx(B.Type);
	const int32_t N = NumSideTalks();
	// Her yeni sohbet çizelgede ileri atlar: aynı konuşma, ötekiler bitmeden yinelenmez
	for (int32_t I = 0; I < N; ++I)
	{
		const FScene& S = Scenes[static_cast<size_t>((Scene * 11 + I * 7) % N)];
		if (S.Who != All && ((S.Who & Who) == 0 || (S.Who & Other) == 0)) continue;
		if ((S.Need == 1 && !bRain) || (S.Need == 3 && bRain) || (S.Need == 2 && (A.Visits == 0 || B.Visits == 0))) continue;
		return S.Say[Beat];
	}
	return {};
}

std::string FGameSim::PickSaying(const FResident& R, FBondState& B, ESay Kind)
{
	const float H = Clock.Hour();
	const EBond Level = Bond(R.Id);
	const EDayMood M = MoodOf(R, Clock.Day);
	uint32_t Now = Weather.IsRaining() ? Rain : Weather.State == EWeather::Sunny && !Clock.LampsOn() ? Clear : 0u;
	Now |= H < 10.5f ? Morning : H >= 11.5f && H < 14.0f ? Noon : H >= 21.0f ? (Late | Evening) : H >= 17.0f ? Evening : 0u;
	if (Clock.IsWeekend()) Now |= Weekend;
	if (Level == EBond::Stranger) Now |= New;
	if (Idx(Level) >= Idx(EBond::Friend)) Now |= Pal;
	if (Level == EBond::Close) Now |= Dear;
	if (R.Doing == EActivity::Work && R.State != EAgentState::Hidden) Now |= Working;
	if (R.Doing == EActivity::Park || R.Doing == EActivity::Play) Now |= InPark;
	if (R.Doing == EActivity::Shrine || R.Doing == EActivity::Mosque) Now |= AtTemple;
	if (R.Doing == EActivity::Market || R.Doing == EActivity::Errand) Now |= Shopping;
	if (R.State == EAgentState::Sitting) Now |= Seated;
	Now |= M == EDayMood::Cheerful ? Cheerful : M == EDayMood::Calm ? Calm : M == EDayMood::Tired ? Tired : M == EDayMood::Grumpy ? Grumpy : Dreamy;
	if (R.P.Chatty > 0.62f) Now |= Chatty;
	if (R.P.Chatty < 0.34f) Now |= Quiet;
	Now |= R.Visits == 0 ? Never : Came;
	if (R.Visits > 0 && R.Affinity < 40.0f) Now |= Upset;
	if (R.Visits > 1 && R.Affinity > 72.0f) Now |= Fan;
	if (B.Gift >= 0 && Clock.Day - B.GiftDay <= 6 && Clock.Day > B.GiftDay) Now |= Gifted;
	if (B.Favors > 0 && Clock.Day - B.FavorDay <= 6) Now |= Helped;
	if (B.Before > 0 && Clock.Day - B.Before >= 3) Now |= Missed;
	if (!R.Friends.empty()) Now |= HasPal;
	if (PhaseV == EDayPhase::Open) Now |= ShopOn;

	const FLine* Table = Kind == ESay::Greet ? Greets : Kind == ESay::Chat ? Chats : Byes;
	const size_t Num = static_cast<size_t>(NumLines(Kind));
	const uint32_t Who = 1u << Idx(R.Type), Hobby = 1u << Idx(HobbyOf(R));
	// Söz seçimi kendi sayacıyla yürür: oyunun rastgele dizisine dokunmaz
	++Life.Said;
	const uint32_t Roll = Mix(Mix(static_cast<uint32_t>(R.Id) + 1u, static_cast<uint32_t>(Clock.Day)), Life.Said);
	const FLine* Best = nullptr;
	for (int32_t Pass = 0; Pass < 3 && !Best; ++Pass) // önce ne bu kişinin ne de mahallenin son söylediği; sonra yalnız bu kişininkiler dışarıda; en son hepsi
	{
		uint32_t Sum = 0;
		auto Weigh = [&](const FLine& L) -> uint32_t
		{
			if (!Fits(L, Who, Hobby, Now)) return 0u;
			const int32_t Id = static_cast<int32_t>(Hash(L.Text));
			if (Pass < 2 && std::find(B.Heard.begin(), B.Heard.end(), Id) != B.Heard.end()) return 0u;
			if (Pass < 1 && std::find(Life.Around.begin(), Life.Around.end(), Id) != Life.Around.end()) return 0u;
			return 1u + 3u * static_cast<uint32_t>(std::popcount(L.When)) + (L.Who != All ? 3u : 0u) + (L.Hobby != 0 ? 4u : 0u) + ((L.When & (Gifted | Helped | Missed | Upset)) != 0 ? 8u : 0u);
		};
		for (size_t I = 0; I < Num; ++I) Sum += Weigh(Table[I]);
		if (Sum == 0) continue;
		uint32_t Left = Roll % Sum;
		for (size_t I = 0; I < Num && !Best; ++I) { const uint32_t W = Weigh(Table[I]); if (W > Left) Best = &Table[I]; else Left -= W; }
	}
	if (!Best) return "Merhaba.";
	const int32_t Id = static_cast<int32_t>(Hash(Best->Text));
	auto Keep = [Id](std::vector<int32_t>& V, size_t Most) { V.push_back(Id); if (V.size() > Most) V.erase(V.begin()); };
	Keep(B.Heard, 30);
	Keep(Life.Around, 12);
	std::string T = Best->Text;
	if (!R.Friends.empty()) Swap(T, "{arkadas}", Town.Residents[static_cast<size_t>(R.Friends[static_cast<size_t>(Roll >> 8) % R.Friends.size()])].Name, true);
	if (B.Gift >= 0 && B.Gift < static_cast<int32_t>(NumGoods)) Swap(T, "{hediye}", Info(static_cast<EGood>(B.Gift)).NameTr);
	Swap(T, "{favori}", Info(R.Favorite).NameTr);
	return T;
}
} // namespace Kofte
