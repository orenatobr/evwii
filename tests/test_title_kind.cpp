// Host test for source/title_kind.h. Build and run:
//   g++ -std=c++20 -Wall -Isource tests/test_title_kind.cpp -o /tmp/test_title_kind && /tmp/test_title_kind
//
// The IDs are the title.tmd IDs of the WUPs that run on the console: the
// GameCube ones are the Nintendont forwarders, the Wii ones are Wii discs.
#include <cstdint>
#include <cstdio>
#include <initializer_list>

#include "title_kind.h"

static const uint64_t gameCubeTitles[] = {
    0x00050002474B4245, // GKBE Baten Kaitos Eternal Wings
    0x0005000247464545, // GFEE Fire Emblem: Path of Radiance
    0x0005000247585045, // GXPE Sphinx and the Cursed Mummy
    0x00050002474D5345, // GMSE Super Mario Sunshine
    0x0005000247344245, // G4BE Resident Evil 4
    0x00050002474A5845, // GJXE Vexx
    0x0005000247324D45, // G2ME Metroid Prime 2
    0x0005000247384D45, // G8ME Paper Mario TTYD
};

static const uint64_t wiiTitles[] = {
    0x0005000252504A45, // RPJE Arc Rise Fantasia
    0x0005000253454D58, // SEMX Disney Epic Mickey
    0x00050002544051D4, // Fire Emblem: Radiant Dawn (random ID)
    0x00050002550E7F94, // GoldenEye 007 (random ID)
    0x00050002524D4350, // RMCP Mario Kart Wii
    0x00050002D0E5A11E, // Metroid: Other M (random ID)
    0x00050002CA585B87, // Pandora's Tower (random ID)
    0x0005000230CA6DC4, // The Last Story (random ID)
    0x00050002534F5550, // SOUP Skyward Sword
    0x0005000253583450, // SX4P Xenoblade
};

int main()
{
    int failures = 0;

    for (uint64_t id : gameCubeTitles) {
        if (!IsGameCubeTitle(id)) {
            std::printf("FAIL: %016llX should be GameCube\n", (unsigned long long) id);
            failures++;
        }
    }

    for (uint64_t id : wiiTitles) {
        if (IsGameCubeTitle(id)) {
            std::printf("FAIL: %016llX should not be GameCube\n", (unsigned long long) id);
            failures++;
        }
    }

    // the Wii U menu, the Homebrew Launcher and an empty ID are not GameCube
    for (uint64_t id : { 0x0005001010040000ull, 0x0005000013374842ull, 0ull }) {
        if (IsGameCubeTitle(id)) {
            std::printf("FAIL: %016llX should not be GameCube\n", (unsigned long long) id);
            failures++;
        }
    }

    // a G followed by bytes that are not ID characters is not a game ID
    if (IsGameCubeTitle(0x0005000247FF0045ull) || IsGameCubeTitle(0x0005000247454100ull)) {
        std::printf("FAIL: non ASCII game ID taken for GameCube\n");
        failures++;
    }

    std::printf(failures ? "%d failure(s)\n" : "ok\n", failures);
    return failures ? 1 : 0;
}
