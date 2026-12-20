# Does a 6-man rotation do anything in the MLB?
**Action plan**
_Italics = complete_

_DATA IMPORT AND CLEAN_
_- Import box score stuff for every start in MLB last year_
_- Sort data by starting pitcher_
_- Filter down to only include games started by guys with more than 9 starts (197 players, about 6.5 per team to account for injury)_
_- Of those guys, filter out guys who came out of the bullpen over ⅔ of the time (gets rid of random spot starts largely)_
_- Also, filter out guys who played for two teams for right now, might bring them back in later but I can’t figure out how to deal with them__

EARLY ANALYSIS:
_- Calculate days of rest and games of rest for each guy between starts and attach to box score line_
_- Aggregate all these guys into a table with averaged out everything (make sure to grab normal box score averages like ERA and K/BB as well as per-start and per-9 measures) including average days of rest and average games of rest_
_- Compare to his team: if average games of rest for a team is closer to 6 than 5, mark them as a 6 man rotation, else, mark as standard_

PLAYER-SPECIFIC ANALYSIS:
- Create a table with regressions weighted by days and games of rest, allowing predictions for deviations from averages based on those values
- This should allow a user to input days and games of rest and receive predicted values for the start based on the player’s average stats and a weight on the rest metrics

COMPARABLES ANALYSIS:
_- Tag every player in the table with whether their team runs a 6-man or 5-man rotation_
- Find the 3 nearest comparables in the other rotation type (within scope of study!!) based on Baseball Savant’s Pitchers by Speed and Movement metric
- Determine based on comps what the person’s statline could look like if their rotation type was switched (weighted averages from the other 3 guys based on how comparable they are)

LARGE-SCALE TEAM/LEAGUE ANALYSIS:
_- Average out pitching performances from starting rotations for teams_
- Compare teams tagged as standard rotations with teams tagged as 6-man rotations in major metrics
- See how many extra days of rest on average a 6-man rotation actually gets a team

BUILD OUT APP:
- Claude :) prompting will be figured out at a later date


**Important random crap**

IDEAS FOR HOW TO HANDLE TWO-TEAM PLAYERS: later

ASSUMPTIONS FOR PREDICTIONS:
- Always assuming no injuries, so 32 starts for 5-man rotation and 27 for 6-man rotation
- No defense adjusted, assuming defense doesn’t change
