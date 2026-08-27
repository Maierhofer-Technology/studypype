"""Small logging helpers retained for compatibility."""


from datetime import datetime

# --------------- logging class ----------------------------------------
# log: print and save print string to log file
class Log:

    # initialize and set output file
    def __init__(self, filename):

        # remember log file
        self.filename = filename

        # save init time
        self.start = datetime.now()

        # initialize stfu bool
        self.stfu = 0

        # log start time
        print("Start Time: " + self.start.strftime("%Y-%m-%d %H:%M:%S")+ "\n")
        file = open(self.filename, "w")
        file.write("Start Time: " + self.start.strftime("%Y-%m-%d %H:%M:%S") + "\n\n")
        file.close()


    # print string and write string to log file
    def log(self, string, nl=True, clog=True):

        if not(self.stfu):

            # log string
            if clog == True:
                print(string)
            file = open(self.filename, "a")
            if nl == True:
                file.write(string + "\n")
            else:
                file.write(string)
            file.close()


    # finish logging and write overall time
    def finish(self):

        # finish time time
        fintime = datetime.now()

        # calculate duration
        duration = fintime - self.start

        # write finish time
        print("\nEnd Time: " + fintime.strftime("%Y-%m-%d %H:%M:%S"))
        print("Duration: " + str(duration))
        file = open(self.filename, "a")
        file.write("\nEnd Time: " + fintime.strftime("%Y-%m-%d %H:%M:%S") + "\n")
        file.write("Duration: " + str(duration) + "\n")
        file.close()


    # set stfu bool
    def setstfu(self, toggle):

        self.stfu = toggle
