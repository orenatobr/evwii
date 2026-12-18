#pragma once

#include <cstdint>

// A GameCube game runs in vWii through a Nintendont forwarder title. Its title
// ID is the type (0005xxxx) followed by the four ASCII characters of the
// GameCube game ID, and GameCube game IDs start with 'G' (GFEE, GXPE, G4BE...).
// Wii titles are either a Wii game ID (RPJE, SMNP: first letter R, S, ...) or
// a random ID, which is never four ID characters starting with 'G' by chance.
constexpr bool IsGameCubeTitle(uint64_t titleId)
{
    for (int shift = 24; shift >= 0; shift -= 8) {
        const uint32_t c = (titleId >> shift) & 0xff;
        if (!((c >= '0' && c <= '9') || (c >= 'A' && c <= 'Z'))) {
            return false;
        }
    }

    return ((titleId >> 24) & 0xff) == 'G';
}
