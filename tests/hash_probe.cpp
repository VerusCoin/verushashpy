// Test-only driver for selecting the CPU backend before initializing Haraka.
#include "crypto/utilstrencodings.h"
#include "solutiondata.h"

#include <iostream>
#include <string>

int main(int argc, char **argv)
{
    if (argc != 2) return 1;
    const std::string backend(argv[1]);
    if (backend == "portable") ForceCPUVerusOptimized(false);
    else if (backend != "native" || !IsCPUVerusOptimized()) return 1;

    CVerusHash::init();
    CVerusHashV2::init();
    if (sodium_init() < 0) return 1;

    std::string mode, hex;
    int version;
    while (std::cin >> mode >> version >> hex)
    {
        auto data = ParseHex(hex == "-" ? "" : hex);
        uint256 digest;
        if (mode == "header")
        {
            CDataStream stream(data, SER_GETHASH, 0);
            CBlockHeader header;
            stream >> header;
            digest = header.GetVerusV2Hash();
        }
        else if (mode == "writer")
        {
            CVerusHashV2 writer(version);
            if (!data.empty()) writer.Write(data.data(), data.size());
            writer.Finalize2b(digest.begin());
        }
        else return 1;
        std::cout << HexStr(digest.begin(), digest.end()) << '\n';
    }
    return 0;
}
