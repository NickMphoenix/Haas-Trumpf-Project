#pragma once
#include <cstdint>
#include <string>
#include <sstream>
#include <iomanip>
#include "osdcomm.h"
#include "coretmpl.h"
#include "strformat.h"
#include "disasmintf.h"
using util::BIT;
using util::string_format;
using offs_t = util::disasm_interface::offs_t;
using u8=uint8_t; using u16=uint16_t; using u32=uint32_t; using u64=uint64_t; using s8=int8_t; using s16=int16_t; using s32=int32_t;
