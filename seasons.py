#! /usr/bin/env python3

import argparse
import calendar
import json
import os
import re
import sys
from datetime import date as CalendarDate, timedelta
from time_utils import calendar_date
from typing import Annotated, Any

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

    return CalendarDate(year, month, date)


def parse_date(date_str, year=None):
    """
    #days[,inc]: start month/day
    #days[,inc]: start month 1st-last_week_of_month day_of_week
    #days[,inc]: list of start date with year: primarily for easter, lunar dates

    """
    if year is None:
        year = CalendarDate.today().year
    if isinstance(date_str, CalendarDate):
        return calendar_date(date_str)
    date = None
    match_month_day = re.match(r"^\s*(\d+)/(\d+)\s*$", date_str)
    if match_month_day:
        date = CalendarDate(year, int(match_month_day.group(1)), int(match_month_day.group(2)))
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
            date = calendar_date(date_str)

    return date


def ensure_date_list(data: Any) -> list[CalendarDate | None]:
    if not isinstance(data, list):
        data = [data]

    ret_list = []
    for d in data:
        if d is None or (isinstance(d, str) and d.casefold() == "default"):
            ret_list.append(None)
        else:
            ret_list.append(parse_date(d))
    return ret_list



# Retain the legacy helper name for callers.
ensure_datetime_list = ensure_date_list


class HolidayDate(BaseModel):
    dates: Annotated[list[CalendarDate | None], BeforeValidator(ensure_date_list)]
    days: int | None = 0
    increment: Annotated[int, Field(gt=0)] | None = 1
    actual: Annotated[CalendarDate, BeforeValidator(parse_date)] | None = None


class HolidayDates(RootModel[dict[str, HolidayDate | str]]):
    def __iter__(self):
        return iter(self.root)

    def __getitem__(self, item):
        return self.root[item]

    def items(self):
        return self.root.items()


class Seasons:
    def __init__(self, season_path, start=None, num=None, year=None):
        self.full_season_path = os.path.abspath(season_path)
        self.month_day_path_dict = {}
        self.month_day_actual_dict = {}
        self.date_path_tuples = []
        with open(season_path, "rb") as season_file:
            self._definitions = json.load(season_file)
        self._calendar_year = None
        self._ensure_year(year if year is not None else (CalendarDate.today().year if start is None else calendar_date(start).year))
        self.print(year=year, start=start,num=num)

    def _ensure_year(self, year):
        if not hasattr(self, '_definitions') or self._calendar_year == year:
            return
        self.month_day_path_dict.clear()
        self.month_day_actual_dict.clear()
        self.date_path_tuples.clear()
        for source_year in (year - 1, year, year + 1):
            self._parse(self._definitions_for_year(source_year), source_year, build=False)
        self._build_lookup(year)
        self._calendar_year = year

    def _definitions_for_year(self, year):
        definitions = {}
        for path, definition in self._definitions.items():
            if path.startswith('#'):
                continue
            definition = dict(definition)
            values = definition['dates']
            if not isinstance(values, list):
                values = [values]
            dates = []
            for value in values:
                if value is None or (isinstance(value, str) and value.casefold() == 'default'):
                    dates.append(None)
                elif str(value).strip() in ('2/29', '02/29') and not calendar.isleap(year):
                    continue
                else:
                    dates.append(parse_date(value, year))
            dates = [d for d in dates if d is None or d.year == year]
            if not dates:
                continue
            definition['dates'] = dates
            if definition.get('actual') is not None:
                definition['actual'] = parse_date(definition['actual'], year)
            definitions[path] = definition
        return HolidayDates.model_validate(definitions)

    def _parse(self, holiday_dates, year=None, build=True):
        if year is None:
            year = CalendarDate.today().year
        for path, holiday_date in holiday_dates.items():
            if path.startswith("#"):
                continue

            if not os.path.isabs(path):
                path = os.path.join(os.path.dirname(self.full_season_path), path)

            # Prefer the artwork for the holiday year, not the current year.
            if os.path.basename(path) == "chinese_new_year.hol":
                holiday_year = (holiday_date.actual or holiday_date.dates[0])
                if holiday_year is not None:
                    yearly_path = os.path.join(
                        os.path.dirname(path),
                        f"chinese_new_year_{holiday_year.year}_ai.hol",
                    )
                    if os.path.isfile(yearly_path):
                        path = yearly_path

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

            self.date_path_tuples.append(
                (
                    abs(holiday_date.days),
                    start,
                    end,
                    holiday_date.increment,
                    actual,
                    path,
                )
            )

        if build:
            self._build_lookup(year)

    def _build_lookup(self, target_year):
        self.date_path_tuples.sort(reverse=True)
        for t in self.date_path_tuples:
            _, start, end, inc, actual, path = t
            while start <= end:
                if target_year is None or start.year == target_year:
                    self.month_day_path_dict[f"{start.month:02d}/{start.day:02d}"] = path
                    self.month_day_actual_dict[f"{start.month:02d}/{start.day:02d}"] = actual
                start += timedelta(days=inc)

        # make sure holiday date is used
        for t in self.date_path_tuples:
            *_, actual, path = t
            if target_year is None or actual.year == target_year:
                self.month_day_path_dict[f"{actual.month:02d}/{actual.day:02d}"] = path
                self.month_day_actual_dict[f"{actual.month:02d}/{actual.day:02d}"] = actual

    def get_file_name_and_actual(self, month_day=None):
        file_name = None
        if month_day is None:
            self._ensure_year(CalendarDate.today().year)
        elif isinstance(month_day, CalendarDate):
            self._ensure_year(month_day.year)
        if month_day is None:
            month_day = CalendarDate.today().strftime("%m/%d")
        elif isinstance(month_day, CalendarDate):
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
        actual = self.month_day_actual_dict.get(
            month_day, None
        )
        return file_name, actual

    def print(self, year=None, start=None, num=365):
        ret_string=""
        if year is None:
            year = CalendarDate.today().year if start is None else calendar_date(start).year
        start = CalendarDate(year, 1, 1) if start is None else calendar_date(start)
        self._ensure_year(year)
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
            "2030/02/03",  # Dog
            "2031/01/23",  # Pig
            "2032/02/11",  # Rat
            "2033/01/31",  # Ox
            "2034/02/19",  # Tiger
            "2035/02/08",  # Rabbit
            "2036/01/28",  # Dragon
            "2037/02/15",  # Snake
            "2038/02/04",  # Horse
            "2039/01/24",  # Sheep/Goat
            "2040/02/12",  # Monkey
            "2041/02/01",  # Rooster
            "2042/01/22",  # Dog
            "2043/02/10",  # Pig
            "2044/01/30",  # Rat
            "2045/02/17",  # Ox
            "2046/02/06",  # Tiger
            "2047/01/26",  # Rabbit
            "2048/02/14",  # Dragon
            "2049/02/02",  # Snake
        ]

        holidays = {
            "new_year": calendar_date(f"{year}/1/1"),
            "mlk": day_of_month(calendar.MONDAY, 3, calendar.JANUARY, year),
            "groundhog": calendar_date(f"{year}/2/2"),
            "valentine": calendar_date(f"{year}/2/14"),
            "chinese_new_year": next((calendar_date(d) for d in chinese_new_year if d.startswith(f"{year}/")), None),
            "presidents": day_of_month(calendar.MONDAY, 3, calendar.FEBRUARY, year),
            "stpatricks": calendar_date(f"{year}/3/17"),
            "daylight_begin": day_of_month(calendar.SUNDAY, 2, calendar.MARCH, year),
            "easter": next((calendar_date(d) for d in easter_dates if d.startswith(f"{year}/")), None),
            "tax": calendar_date(f"{year}/4/15"),
            "cinco_de_mayo": calendar_date(f"{year}/5/5"),
            "mothers": day_of_month(calendar.SUNDAY, 2, calendar.MAY, year),
            "memorial": day_of_month(calendar.MONDAY, 5, calendar.MAY, year),
            "fathers": day_of_month(calendar.SUNDAY, 3, calendar.JUNE, year),
            "july4th": calendar_date(f"{year}/7/4"),
            "labor": day_of_month(calendar.MONDAY, 1, calendar.SEPTEMBER, year),
            "halloween": calendar_date(f"{year}/10/31"),
            "daylight_end": day_of_month(calendar.SUNDAY, 1, calendar.NOVEMBER, year),
            "veteran": calendar_date(f"{year}/11/11"),
            "thanksgiving": day_of_month(calendar.THURSDAY, 4, calendar.NOVEMBER, year),
            "christmas": calendar_date(f"{year}/12/25"),
            "kwanzaa": calendar_date(f"{year}/12/26"),
            "hanukkah_begin": next((calendar_date(d) for d in hanukkah_start if d.startswith(f"{year}/")), None),
            "hanukkah_end": next((calendar_date(d) for d in hanukkah_end if d.startswith(f"{year}/")), None),
        }

        dates_to_names = {}
        for holiday, date in holidays.items():
            if date is not None:
                dates_to_names[date] = holiday

        date = calendar_date(f"{year}/1/1")
        last_filename = ""
        num_printed = 0
        while date.year <= year:
            name = dates_to_names.get(date, "")
            md = date.strftime("%m/%d")
            filename, actual = self.get_file_name_and_actual(md)

            if date >= start:
                if filename != last_filename or name != "":
                    num_printed += 1
                    if num_printed <= num:
                        line=f"{name:>16s} {md}: {filename}"
                        if actual:
                            line+=f" # {actual.month:02d}/{actual.day:02d}"
                        ret_string+=f"{line}\n"
                        print(line)

                last_filename = filename

            date += timedelta(days=1)

        return ret_string

def main():
    parser = argparse.ArgumentParser(description="Print the holiday display schedule")
    parser.add_argument("config", help="Season configuration file")
    parser.add_argument("start", nargs="?", type=calendar_date, help="Start date")
    parser.add_argument("num", nargs="?", type=int, default=365, help="Maximum entries")
    parser.add_argument("--year", type=int, help="Calendar year to report")
    args = parser.parse_args()
    if args.year is not None and not 2 <= args.year <= 9998:
        parser.error("--year must be between 2 and 9998")
    if args.year is not None and args.start is not None and args.start.year != args.year:
        parser.error("start date must be in --year")
    Seasons(args.config, args.start, args.num, year=args.year)


if __name__ == "__main__":
    main()
    sys.exit()
