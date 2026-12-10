namespace Yeelight.TestApp.Services
{
    using System;
    using System.Collections.Generic;

    /// <summary>
    /// A list that never grows past a capacity, for what the app records while it runs (the log, the events): the oldest entries are let go of
    /// when there are too many, so that a session that runs for days does not run out of memory. It can also be given a budget for the weight
    /// of what it holds (the bytes of the text of its entries): the count alone does not bound the memory when an entry can be large, and a
    /// device that is not what it says it is decides how large. Every entry gets a number that only grows
    /// (<see cref="Sequence"/>), which is how a page asks for what is new since it looked last. It is safe to use from every thread.
    /// </summary>
    /// <typeparam name="T">The type of the entries.</typeparam>
    internal sealed class BoundedBuffer<T>
        where T : class
    {
        private readonly object _gate = new();
        private readonly List<T> _items = [];
        private readonly Action<T, long> _number;
        private readonly Func<T, long>? _weigh;
        private readonly long _maxWeight;
        private readonly int _capacity;
        private readonly int _slack;
        private long _weight;
        private long _last;
        private long _first = 1;

        /// <summary>
        /// Initializes a new instance of the <see cref="BoundedBuffer{T}"/> class.
        /// </summary>
        /// <param name="capacity">How many entries are kept, at least 10.</param>
        /// <param name="number">Gives an entry its number, when it is added.</param>
        /// <param name="weigh">Tells the weight of an entry (for example its bytes), which must not change while it is kept; <c>null</c> for no budget.</param>
        /// <param name="maxWeight">The most weight that the entries hold together, at least 1; the oldest are let go of when it is more. The newest entry is always kept.</param>
        public BoundedBuffer(int capacity, Action<T, long> number, Func<T, long>? weigh = null, long maxWeight = long.MaxValue)
        {
            ArgumentOutOfRangeException.ThrowIfLessThan(capacity, 10);
            ArgumentNullException.ThrowIfNull(number);
            ArgumentOutOfRangeException.ThrowIfLessThan(maxWeight, 1);
            this._capacity = capacity;
            this._slack = Math.Max(1, capacity / 10);
            this._number = number;
            this._weigh = weigh;
            this._maxWeight = maxWeight;
        }

        /// <summary>Gets the number of the entry that was added last (0 when none was added yet). It never decreases, not even when the entries are cleared.</summary>
        public long Sequence
        {
            get
            {
                lock (this._gate)
                {
                    return this._last;
                }
            }
        }

        /// <summary>Gets the number of the oldest entry that is still kept, or the number that the next entry gets when there are none.</summary>
        public long OldestSequence
        {
            get
            {
                lock (this._gate)
                {
                    return this._first;
                }
            }
        }

        /// <summary>Gets the number of entries that are kept.</summary>
        public int Count
        {
            get
            {
                lock (this._gate)
                {
                    return this._items.Count;
                }
            }
        }

        /// <summary>Gets the weight of the entries that are kept (0 when the buffer has no budget).</summary>
        public long Weight
        {
            get
            {
                lock (this._gate)
                {
                    return this._weight;
                }
            }
        }

        /// <summary>Adds an entry, and numbers it.</summary>
        /// <param name="item">The entry.</param>
        /// <returns>The number of the entry.</returns>
        public long Add(T item)
        {
            ArgumentNullException.ThrowIfNull(item);
            lock (this._gate)
            {
                this._last++;
                this._number(item, this._last);
                this._items.Add(item);
                this._weight += this._weigh?.Invoke(item) ?? 0;

                // Let go of a tenth at a time, so that the cost of removing from the front is not paid for every entry that is added.
                if (this._items.Count > this._capacity + this._slack || this._weight > this._maxWeight)
                {
                    this.Trim();
                }

                return this._last;
            }
        }

        /// <summary>Gets a copy of the entries that are kept, the oldest first.</summary>
        /// <returns>The entries.</returns>
        public IReadOnlyList<T> Snapshot()
        {
            lock (this._gate)
            {
                return this._items.ToArray();
            }
        }

        /// <summary>Gets the entries that were added after the one with a given number.</summary>
        /// <param name="sequence">The number of the last entry that the caller has seen (0 for none).</param>
        /// <returns>The entries that are newer and still kept, the oldest first.</returns>
        public IReadOnlyList<T> Since(long sequence)
        {
            lock (this._gate)
            {
                var index = (int)Math.Clamp(sequence + 1 - this._first, 0, this._items.Count);
                return index == 0 ? [.. this._items] : this._items.GetRange(index, this._items.Count - index);
            }
        }

        /// <summary>Lets go of every entry. The numbers continue where they were.</summary>
        public void Clear()
        {
            lock (this._gate)
            {
                this._items.Clear();
                this._weight = 0;
                this._first = this._last + 1;
            }
        }

        // Under the lock. Down to the capacity, and, when the budget is spent, to nine tenths of it (so that the next entries do not each
        // pay for a removal); the entry that was added last stays, however heavy it is.
        private void Trim()
        {
            var weight = this._weight;
            var keepWeight = weight > this._maxWeight ? this._maxWeight - (this._maxWeight / 10) : long.MaxValue;
            var surplus = Math.Max(0, this._items.Count - this._capacity);
            var remove = 0;
            while (remove < this._items.Count - 1 && (remove < surplus || weight > keepWeight))
            {
                weight -= this._weigh?.Invoke(this._items[remove]) ?? 0;
                remove++;
            }

            this._items.RemoveRange(0, remove);
            this._first += remove;
            this._weight = weight;
        }
    }
}
