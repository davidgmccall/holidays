import sys
import traceback

from global_vars import Vars


print_exception_count = 0

def print_exception(*args):
    global print_exception_count
    print_exception_count += 1
    try:
        if Vars.DEBUG:
            _, err, tb = sys.exc_info()
            frame = tb.tb_frame
            line_num = str(tb.tb_lineno)
            func_name = frame.f_code.co_name
            if func_name not in Vars.IGNORE:
                fargs = "("
                for v in frame.f_code.co_varnames:
                    if v != "self":
                        if v in frame.f_locals:
                            vstr = str(frame.f_locals[v])
                            if len(vstr) > 4096:
                                vstr = f"{vstr[:2045]}...{vstr[-2045:]}"
                            fargs += v + "=" + vstr + ", "
                        else:
                            fargs += v + "=???, "
                fargs += ")"
                if len(args) == 1:
                    real_func_name = args[0]
                    prev_frame = frame.f_back
                    count = 0
                    prev_line_num = None
                    while prev_frame and count < 10:
                        if prev_frame.f_code.co_name == real_func_name:
                            prev_line_num = str(prev_frame.f_back.f_lineno)
                            prev_frame = None
                        else:
                            prev_frame = prev_frame.f_back
                        count += 1
                    if prev_line_num:
                        print(
                            "Exception: "
                            + func_name
                            + "<"
                            + real_func_name
                            + ">#"
                            + line_num
                            + "#"
                            + prev_line_num
                        )
                    else:
                        print(
                            "Exception: "
                            + func_name
                            + "<"
                            + real_func_name
                            + ">#"
                            + line_num
                        )
                else:
                    print("Exception: " + func_name + "#" + line_num)
                print("           ", fargs)
                print("           ", err)
                if Vars.TRACE:
                    traceback.print_stack()

        if print_exception_count > 1:
            sys.exit(69)
            
    except Exception as e:
        print(f"print_exception: {e}")
        sys.exit(66)

    print_exception_count = 0
    
