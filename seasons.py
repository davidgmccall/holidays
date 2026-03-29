#! /usr/bin/env python3

import calendar
import json
import os
import re
import sys
from datetime import datetime, timedelta
from typing import Annotated, Any

from dateutil import parser
from pydantic import BaseModel, BeforeValidator, Field, RootModel


def day_of_month(day: int, week: int, month: int, year: int):
    """
    week negative or >4 for last of month
    use calendar.NAME for day and month
    """
    if 1 <= week <= 4:
        date = list(
            filter(
                (0).__ne__, [week[day] for week in calendar.monthcalendar(year, month)]
            )
        )[week - 1]
    else:
        date = max(week[day] for week in calendar.monthcalendar(year, month))

    return parser.parse(f"{year}-{month}-{date}")


def parse_date(date_str, year=datetime.now().year):
    """
    #days[,inc]: start month/day
    #days[,inc]: start month 1st-last_week_of_month day_of_week
    #days[,inc]: list of start date with year: primarily for easter, lunar dates

    """
    date = None
    match_month_day = re.match(r"^\s*(\d+)/(\d+)\s*$", date_str)
    if match_month_day:
        date = parser.parse(
            f"{year}/{match_month_day.group(1).zfill(2)}/{match_month_day.group(2).zfill(2)}"
        )
    else:
        match_month_day = re.match(
            r"^\s*((\d+)[dhnrst]{2}|last)\s+(\S+)\s+(in|of)\s+(\S+)\s*$",
            date_str,
            re.IGNORECASE,
        )
        if match_month_day:
            month = calendar.Month[match_month_day.group(5).upper()]
            if match_month_day.group(2):
                week = int(match_month_day.group(2))
            else:
                week = 5
            day = calendar.Day[match_month_day.group(3).upper()]

            date = day_of_month(day, week, month, year)

        else:
            date = parser.parse(date_str)

    return date


def ensure_datetime_list(data: Any) -> list[datetime | None]:
    if not isinstance(data, list):
        data = [data]

    ret_list = []
    for d in data:
        if d.casefold() == "default":
            ret_list.append(None)
        else:
            ret_list.append(parse_date(d))
    return ret_list


class HolidayDate(BaseModel):
    dates: Annotated[list[datetime | None], BeforeValidator(ensure_datetime_list)]
    days: int | None = 0
    increment: Annotated[int, Field(gt=0)] | None = 1
    actual: Annotated[datetime, BeforeValidator(parse_date)] | None = None


class HolidayDates(RootModel[dict[str, HolidayDate | str]]):
    def __iter__(self):
        return iter(self.root)

    def __getitem__(self, item):
        return self.root[item]

    def items(self):
        return self.root.items()


class Seasons:
    def __init__(self, season_path, start=None, num=None):
        self.full_season_path = os.path.abspath(season_path)
        self.month_day_path_dict = {}
        with open(season_path, "rb") as season_file:
            holiday_dates = HolidayDates.model_validate(json.load(season_file))
            self._parse(holiday_dates)

        self.print(start=start,num=num)

    def _parse(self, holiday_dates, year=datetime.now().year):
        date_path_tuples = []
        for path, holiday_date in holiday_dates.items():
            if path.startswith("#"):
                continue

            if not os.path.isabs(path):
                path = os.path.join(os.path.dirname(self.full_season_path), path)

            if not os.path.isfile(path):
                print(f"Skipping: DOES NOT EXIST: {path} --- default")
                continue

            if holiday_date.dates[0] is None:
                self.month_day_path_dict["default"] = path
                continue

            start = [d for d in holiday_date.dates if d.year == year][0]

            actual = start if holiday_date.actual is None else holiday_date.actual

            end = start + timedelta(days=holiday_date.days)

            if start >= end:
                start, end = end, start

            date_path_tuples.append(
                (
                    abs(holiday_date.days),
                    start,
                    end,
                    holiday_date.increment,
                    actual,
                    path,
                )
            )

        date_path_tuples.sort(reverse=True)
        for t in date_path_tuples:
            _, start, end, inc, _actual, path = t
            while start <= end:
                self.month_day_path_dict[f"{start.month:02d}/{start.day:02d}"] = path
                start += timedelta(days=inc)

        # make sure holiday date is used
        for t in date_path_tuples:
            *_, actual, path = t
            self.month_day_path_dict[f"{actual.month:02d}/{actual.day:02d}"] = path

    def get_file_name(self, month_day=None):
        file_name = None
        if month_day is None:
            month_day = datetime.today().strftime("%m/%d")
        elif isinstance(month_day, datetime):
            month_day = month_day.strftime("%m/%d")
        else:
            match_month_day = re.match(r"(\d+)/(\d+)", str(month_day))
            if match_month_day:
                month_day = (
                    f"{match_month_day.group(1).zfill(2)}/"
                    f"{match_month_day.group(2).zfill(2)}"
                )

        file_name = self.month_day_path_dict.get(
            month_day, self.month_day_path_dict["default"]
        )

        return file_name

    def print(self, year=datetime.now().year, start=parser.parse(f"{datetime.now().year}/1/1"), num=365):
        ret_string=""
        if start is None:
            start=parser.parse(f"{datetime.now().year}/1/1")
        if num is None:
            num=365
        easter_dates = [
            "2026/4/5",
            "2027/3/28",
            "2028/4/16",
            "2029/4/1",
            "2030/4/21",
            "2031/4/13",
            "2032/3/28",
            "2033/4/17",
            "2034/4/9",
            "2035/3/25",
            "2036/4/13",
            "2037/4/5",
            "2038/4/25",
            "2039/4/10",
            "2040/4/1",
            "2041/4/21",
            "2042/4/6",
            "2043/3/29",
            "2044/4/17",
            "2045/4/9",
            "2046/3/25",
            "2047/4/14",
            "2048/4/5",
            "2049/4/18",
        ]
        hanukkah_start = [
            "2026/12/04",
            "2027/12/24",
            "2028/12/12",
            "2029/12/01",
            "2030/12/20",
            "2031/12/10",
            "2032/11/28",
            "2033/12/17",
            "2034/12/07",
            "2035/12/26",
            "2036/12/14",
            "2037/12/04",
            "2038/12/24",
            "2039/12/13",
            "2040/12/02",
            "2041/12/21",
            "2042/12/11",
            "2043/11/30",
        ]
        hanukkah_end = [
            "2026/12/12",
            "2027/01/01",
            "2028/12/20",
            "2029/12/09",
            "2030/12/28",
            "2031/12/18",
            "2032/12/06",
            "2033/12/25",
            "2034/12/15",
            "2036/01/03",
            "2036/12/22",
            "2037/12/12",
            "2039/01/01",
            "2039/12/21",
            "2040/12/10",
            "2041/12/29",
            "2042/12/19",
            "2043/12/08",
        ]
        chinese_new_year = [
            "2022/02/01",  # Tiger
            "2023/01/22",  # Rabbit
            "2024/02/10",  # Dragon
            "2025/01/29",  # Snake
            "2026/02/17",  # Horse
            "2027/02/06",  # Sheep/Goat
            "2028/01/26",  # Monkey
            "2029/02/13",  # Rooster
            "2030/02/02",  # Dog
            "2031/02/23",  # Rat
            "2032/02/11",  # Ox
            "2033/01/31",  # Tiger
            "2034/02/19",  # Rabbit
            "2035/02/08",  # Dragon
            "2036/01/28",  # Snake
            "2037/02/15",  # Horse
            "2038/02/04",  # Sheep/Goat
            "2039/01/24",  # Monkey
            "2040/02/12",  # Rooster
            "2041/02/01",  # Dog
            "2042/01/22",  # Rat
            "2043/02/10",  # Ox
            "2044/01/30",  # Tiger
            "2045/02/17",  # Rabbit
            "2046/02/06",  # Dragon
            "2047/01/26",  # Snake
            "2048/02/14",  # Horse
            "2049/02/02",  # Sheep/Goat
        ]

        holidays = {
            "new_year": parser.parse(f"{year}/1/1"),
            "mlk": day_of_month(calendar.MONDAY, 3, calendar.JANUARY, year),
            "groundhog": parser.parse(f"{year}/2/2"),
            "valentine": parser.parse(f"{year}/2/14"),
            "chinese_new_year": parser.parse(
                [d for d in chinese_new_year if d.startswith(f"{year}")][0]
            ),
            "presidents": day_of_month(calendar.MONDAY, 3, calendar.FEBRUARY, year),
            "stpatricks": parser.parse(f"{year}/3/17"),
            "daylight_begin": day_of_month(calendar.SUNDAY, 2, calendar.MARCH, year),
            "easter": parser.parse(
                [d for d in easter_dates if d.startswith(f"{year}")][0]
            ),
            "tax": parser.parse(f"{year}/4/15"),
            "cinco_de_mayo": parser.parse(f"{year}/5/5"),
            "mothers": day_of_month(calendar.SUNDAY, 2, calendar.MAY, year),
            "memorial": day_of_month(calendar.MONDAY, 5, calendar.MAY, year),
            "fathers": day_of_month(calendar.SUNDAY, 3, calendar.JUNE, year),
            "july4th": parser.parse(f"{year}/7/4"),
            "labor": day_of_month(calendar.MONDAY, 1, calendar.SEPTEMBER, year),
            "halloween": parser.parse(f"{year}/10/31"),
            "daylight_end": day_of_month(calendar.SUNDAY, 1, calendar.NOVEMBER, year),
            "veteran": parser.parse(f"{year}/11/11"),
            "thanksgiving": day_of_month(calendar.THURSDAY, 4, calendar.NOVEMBER, year),
            "christmas": parser.parse(f"{year}/12/25"),
            "kwanzaa": parser.parse(f"{year}/12/26"),
            "hanukkah_begin": parser.parse(
                [d for d in hanukkah_start if d.startswith(f"{year}")][0]
            ),
            "hanukkah_end": parser.parse(
                [d for d in hanukkah_end if d.startswith(f"{year}")][0]
            ),
        }

        dates_to_names = {}
        for holiday, date in holidays.items():
            dates_to_names[date] = holiday

        date = parser.parse(f"{year}/1/1")
        last_filename = ""
        num_printed = 0
        while date.year <= year:
            name = dates_to_names.get(date, "")
            md = date.strftime("%m/%d")
            filename = self.get_file_name(md)

            if date >= start:
                if filename != last_filename or name != "":
                    num_printed += 1
                    if num_printed <= num:
                        line=f"{name:>16s} {md}: {self.get_file_name(md)}"
                        ret_string+=f"{line}\n"
                        print(line)

                last_filename = filename

            date += timedelta(days=1)

        return ret_string

if __name__ == "__main__":
    config = sys.argv[1]
    if len(sys.argv)>2:
        start=parser.parse(sys.argv[2])
    else:
        start=parser.parse(f"{datetime.now().year}/1/1")  
    if len(sys.argv)>3:
        num=int(sys.argv[3])
    else:
        num=365
    Seasons(sys.argv[1],start,num)

    sys.exit()
