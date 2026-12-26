#include "emu.h"
#include "upd78k3d.h"
#include <cstdio>
#include <vector>
#include <fstream>
#include <iostream>

int main(int c,char**v){
  std::ifstream f(v[1],std::ios::binary);std::vector<uint8_t> d((std::istreambuf_iterator<char>(f)),{});
  unsigned start=strtoul(v[2],0,16), end=strtoul(v[3],0,16);
  upd78322_disassembler dd; util::disasm_interface &dis=dd;
  struct buf: util::disasm_interface::data_buffer{ std::vector<uint8_t>&d; buf(std::vector<uint8_t>&x):d(x){}
    u8 r8(offs_t p) const override{return p<d.size()?d[p]:0xff;}
    u16 r16(offs_t p) const override{return r8(p)|r8(p+1)<<8;}
    u32 r32(offs_t p) const override{return r16(p)|r16(p+2)<<16;}
    u64 r64(offs_t p) const override{return r32(p)|(u64)r32(p+4)<<32;}
    } b(d);
  for(unsigned pc=start;pc<end;){
    std::ostringstream s; offs_t r=dis.disassemble(s,pc,b,b); unsigned len=r&util::disasm_interface::LENGTHMASK; if(!len)len=1;
    printf("%04X: ",pc); for(unsigned i=0;i<6;i++) if(i<len)printf("%02X ",d[pc+i]); else printf("   ");
    printf(" %s\n",s.str().c_str()); pc+=len;}
}
