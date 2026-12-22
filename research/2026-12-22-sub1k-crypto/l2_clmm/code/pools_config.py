POOLS = [
    # --- REGIME 1: CORRELATED / PEGGED / MEAN-REVERTING (7 pools) ---
    {"id": "arb_uni_usdc_usdt_1bp",   "chain": "arbitrum", "dex": "univ3",      "regime": "correlated", "name": "USDC/USDT 0.01%",   "address": "0xbe3ad6a5669dc0b8b12febc03608860c31e2eef6", "hl_hedge": None},
    {"id": "base_slip_usdt_usdc_1bp", "chain": "base",     "dex": "slipstream", "regime": "correlated", "name": "USDT/USDC CL1",     "address": "0xa41bc0affba7fd420d186b84899d7ab2ac57fcd1", "hl_hedge": None},
    {"id": "arb_uni_cbbtc_wbtc_1bp",  "chain": "arbitrum", "dex": "univ3",      "regime": "correlated", "name": "cbBTC/WBTC 0.01%",  "address": "0x9b42809aaae8d088ee01fe637e948784730f0386", "hl_hedge": None},
    {"id": "arb_uni_eure_usdc_5bp",   "chain": "arbitrum", "dex": "univ3",      "regime": "correlated", "name": "EURe/USDC 0.05%",   "address": "0x529ed071c8c242659b19fa79308db84cef0393f0", "hl_hedge": None},
    {"id": "base_slip_eurc_usdc_1bp", "chain": "base",     "dex": "slipstream", "regime": "correlated", "name": "EURC/USDC CL1",     "address": "0xc5e51044eb7318950b1afb044fccfb25782c48c1", "hl_hedge": None},
    {"id": "arb_uni_wsteth_weth_1bp", "chain": "arbitrum", "dex": "univ3",      "regime": "correlated", "name": "wstETH/WETH 0.01%", "address": "0x35218a1cbac5bbc3e57fd9bd38219d37571b3537", "hl_hedge": None},
    {"id": "base_uni_wsteth_weth_1bp","chain": "base",     "dex": "univ3",      "regime": "correlated", "name": "wstETH/WETH 0.01%", "address": "0x20e068d76f9e90b90604500b84c7e19dcb923e7e", "hl_hedge": None},
    {"id": "base_slip_cbeth_weth_5bp","chain": "base",     "dex": "slipstream", "regime": "correlated", "name": "cbETH/WETH CL50",   "address": "0x47ca96ea59c13f72745928887f84c9f52c3d7348", "hl_hedge": None},

    # --- REGIME 2: VOLATILE MAJORS (11 pools) ---
    {"id": "arb_uni_weth_usdc_5bp",   "chain": "arbitrum", "dex": "univ3",      "regime": "major", "name": "WETH/USDC 0.05%",  "address": "0xc6962004f452be9203591991d15f6b388e09e8d0", "hl_hedge": "ETH"},
    {"id": "arb_uni_weth_usdc_30bp",  "chain": "arbitrum", "dex": "univ3",      "regime": "major", "name": "WETH/USDC 0.30%",  "address": "0xc473e2aee3441bf9240be85eb122abb059a3b57c", "hl_hedge": "ETH"},
    {"id": "arb_uni_wbtc_usdc_5bp",   "chain": "arbitrum", "dex": "univ3",      "regime": "major", "name": "WBTC/USDC 0.05%",  "address": "0x0e4831319a50228b9e450861297ab92dee15b44f", "hl_hedge": "BTC"},
    {"id": "arb_uni_wbtc_weth_5bp",   "chain": "arbitrum", "dex": "univ3",      "regime": "major", "name": "WBTC/WETH 0.05%",  "address": "0x2f5e87c9312fa29aed5c179e456625d79015299c", "hl_hedge": "BTC_ETH"},
    {"id": "arb_cam_weth_usdc",       "chain": "arbitrum", "dex": "algebra",    "regime": "major", "name": "WETH/USDC Camelot","address": "0xb1026b8e7276e7ac75410f1fcbbe21796e8f7526", "hl_hedge": "ETH"},
    {"id": "base_uni_weth_usdc_5bp",  "chain": "base",     "dex": "univ3",      "regime": "major", "name": "WETH/USDC 0.05%",  "address": "0xd0b53d9277642d899df5c87a3966a349a798f224", "hl_hedge": "ETH"},
    {"id": "base_uni_weth_usdc_30bp", "chain": "base",     "dex": "univ3",      "regime": "major", "name": "WETH/USDC 0.30%",  "address": "0x6c561b446416e1a00e8e93e221854d6ea4171372", "hl_hedge": "ETH"},
    {"id": "base_uni_cbbtc_usdc_5bp", "chain": "base",     "dex": "univ3",      "regime": "major", "name": "cbBTC/USDC 0.05%", "address": "0xfbb6eed8e7aa03b138556eedaf5d271a5e1e43ef", "hl_hedge": "BTC"},
    {"id": "base_uni_cbbtc_weth_5bp", "chain": "base",     "dex": "univ3",      "regime": "major", "name": "cbBTC/WETH 0.05%", "address": "0x7aea2e8a3843516afa07293a10ac8e49906dabd1", "hl_hedge": "BTC_ETH"},
    {"id": "base_slip_weth_usdc",     "chain": "base",     "dex": "slipstream", "regime": "major", "name": "WETH/USDC Slip",   "address": "0xb2cc224c1c9fee385f8ad6a55b4d94e92359dc59", "hl_hedge": "ETH"},
    {"id": "base_slip_cbbtc_usdc",    "chain": "base",     "dex": "slipstream", "regime": "major", "name": "cbBTC/USDC Slip",  "address": "0x4e962bb3889bf030368f56810a9c96b83cb3e778", "hl_hedge": "BTC"},

    # --- REGIME 3: MID-CAP / ALT / HIGH-FEE / INCENTIVE-BOOSTED (11 pools) ---
    {"id": "arb_uni_arb_weth_5bp",    "chain": "arbitrum", "dex": "univ3",      "regime": "midcap", "name": "ARB/WETH 0.05%",    "address": "0xc6f780497a95e246eb9449f5e4770916dcd6396a", "hl_hedge": "ARB_ETH"},
    {"id": "arb_uni_link_weth_5bp",   "chain": "arbitrum", "dex": "univ3",      "regime": "midcap", "name": "LINK/WETH 0.05%",   "address": "0x91308bc9ce8ca2db82aa30c65619856cc939d907", "hl_hedge": "LINK_ETH"},
    {"id": "arb_uni_pendle_weth_5bp", "chain": "arbitrum", "dex": "univ3",      "regime": "midcap", "name": "PENDLE/WETH 0.05%", "address": "0xb08a8794a5d3ccca3725d92964696858d3201909", "hl_hedge": "PENDLE_ETH"},
    {"id": "arb_cam_arb_weth",        "chain": "arbitrum", "dex": "algebra",    "regime": "midcap", "name": "ARB/WETH Camelot",  "address": "0xe51635ae8136abac44906a8f230c2d235e9c195f", "hl_hedge": "ARB_ETH"},
    {"id": "arb_cam_gmx_weth",        "chain": "arbitrum", "dex": "algebra",    "regime": "midcap", "name": "GMX/WETH Camelot",  "address": "0xc99be44383bc8d82357f5a1d9ae9976ee9d75bee", "hl_hedge": "GMX_ETH"},
    {"id": "arb_cam_gns_weth",        "chain": "arbitrum", "dex": "algebra",    "regime": "midcap", "name": "GNS/WETH Camelot",  "address": "0x9b6ff025aee245d314c09f57b72f0de6e231c3a6", "hl_hedge": None},
    {"id": "base_uni_aero_usdc_5bp",  "chain": "base",     "dex": "univ3",      "regime": "midcap", "name": "AERO/USDC 0.05%",   "address": "0xe5b5f522e98b5a2baae212d4da66b865b781db97", "hl_hedge": "AERO"},
    {"id": "base_uni_morpho_weth_30bp","chain":"base",     "dex": "univ3",      "regime": "midcap", "name": "MORPHO/WETH 0.30%", "address": "0x2f42df4af5312b492e9d7f7b2110d9c7bf2d9e4f", "hl_hedge": "MORPHO_ETH"},
    {"id": "base_uni_vvv_usdc_30bp",  "chain": "base",     "dex": "univ3",      "regime": "midcap", "name": "VVV/USDC 0.30%",    "address": "0x67a11022b7b6ed66f81233f6c8ed6e48f7826530", "hl_hedge": "VVV"},
    {"id": "base_slip_virtual_weth",  "chain": "base",     "dex": "slipstream", "regime": "midcap", "name": "VIRTUAL/WETH Slip", "address": "0xc200f21efe67c7f41b81a854c26f9cda80593065", "hl_hedge": "VIRTUAL_ETH"},
    {"id": "base_slip_aero_usdc",     "chain": "base",     "dex": "slipstream", "regime": "midcap", "name": "AERO/USDC Slip",    "address": "0xbe00ff35af70e8415d0eb605a286d8a45466a4c1", "hl_hedge": "AERO"},
    {"id": "base_slip_brett_weth",    "chain": "base",     "dex": "slipstream", "regime": "midcap", "name": "BRETT/WETH Slip",   "address": "0x4e829f8a5213c42535ab84aa40bd4adcce9cba02", "hl_hedge": "BRETT_ETH"},
]
