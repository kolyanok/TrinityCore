FROM tc-pr-review:questitems
COPY QuestHandler.cpp /src/TrinityCore/src/server/game/Handlers/QuestHandler.cpp
COPY no_pch_check.py /tmp/no_pch_check.py
RUN python3 /tmp/no_pch_check.py
