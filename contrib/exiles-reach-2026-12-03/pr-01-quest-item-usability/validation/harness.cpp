#include "QuestPackets.h"
#include "PacketUtilities.h"
#include <algorithm>
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>
#include <vector>

namespace {
uint32 ReadU32(std::istream& in) {
    uint8 b[4]; in.read(reinterpret_cast<char*>(b),4);
    if (!in) throw std::runtime_error("Truncated fixture header");
    return uint32(b[0]) | (uint32(b[1])<<8) | (uint32(b[2])<<16) | (uint32(b[3])<<24);
}
std::vector<uint8> ReadBytes(std::istream& in, uint32 count) {
    if (count>1024*1024) throw std::runtime_error("Unexpected fixture size");
    std::vector<uint8> b(count); if (count) in.read(reinterpret_cast<char*>(b.data()),count);
    if (!in) throw std::runtime_error("Truncated fixture payload");
    return b;
}
WorldPacket Packet(std::vector<uint8> const& bytes) {
    WorldPacket p(CMSG_QUERY_QUEST_ITEM_USABILITY,bytes.size());
    if (!bytes.empty()) p.append(bytes.data(),bytes.size()); return p;
}
void Require(bool condition, char const* message) {
    if (!condition) throw std::runtime_error(message);
}
}
int main(int argc, char** argv) {
    try {
        Require(argc==2,"Expected fixture path");
        std::ifstream in(argv[1],std::ios::binary);
        char magic[8]; in.read(magic,8);
        Require(in && std::equal(magic,magic+8,"QITU1\0\0\0"),"Bad fixture magic");
        uint32 count=ReadU32(in),golden=0,synthetic=0,rejected=0;
        for (uint32 index=0;index<count;++index) {
            uint32 kind=ReadU32(in),qno=ReadU32(in),rno=ReadU32(in);
            uint32 qsize=ReadU32(in),rsize=ReadU32(in),bsize=ReadU32(in);
            auto q=ReadBytes(in,qsize),expected=ReadBytes(in,rsize),bits=ReadBytes(in,bsize);
            try {
                WorldPackets::Quest::QueryQuestItemUsability query(Packet(q));
                if (kind>=2) {
                    bool caught=false;
                    try { query.Read(); }
                    catch (WorldPackets::PacketArrayMaxCapacityException const&) {
                        Require(kind==2,"Truncated packet raised capacity exception"); caught=true;
                    }
                    catch (ByteBufferPositionException const&) {
                        Require(kind==3,"Oversized count was not rejected before GUID read"); caught=true;
                    }
                    Require(caught,"Malformed query was accepted"); ++rejected; continue;
                }
                query.Read();
                Require(query.GetRawPacket()->rpos()==q.size(),"Query parser left unread bytes");
                Require(query.ItemGUIDs.size()==bits.size(),"Query item count differs from expected bits");
                WorldPackets::Quest::QuestItemUsabilityResponse response;
                response.TargetGUID=query.TargetGUID;
                for (std::size_t i=0;i<query.ItemGUIDs.size();++i)
                    response.ItemsData.emplace_back(query.ItemGUIDs[i],bits[i]!=0);
                WorldPacket const* written=response.Write();
                Require(written->size()==expected.size(),"Response size differs from golden payload");
                auto mismatch=std::mismatch(expected.begin(),expected.end(),written->data());
                if (mismatch.first!=expected.end()) {
                    std::cerr<<"First differing payload byte offset="<<std::distance(expected.begin(),mismatch.first)<<"\n";
                    throw std::runtime_error("Response bytes differ from golden payload");
                }
                if (kind==0) ++golden; else ++synthetic;
            } catch (std::exception const& e) {
                // Never print full payload bytes or GUIDs.
                std::cerr<<"FAIL fixture="<<index<<" kind="<<kind<<" queryPacket="<<qno<<" responsePacket="<<rno<<" reason="<<e.what()<<"\n";
                return 1;
            }
        }
        Require(golden==133,"Expected all 133 Retail pairs");
        Require(in.peek()==std::char_traits<char>::eof(),"Trailing fixture data");
        std::cout<<"PASS Retail golden pairs="<<golden<<" synthetic packing cases="<<synthetic<<" rejected malformed/truncated="<<rejected<<"\n";
    } catch (std::exception const& e) { std::cerr<<"FAIL "<<e.what()<<"\n";return 1; }
}
